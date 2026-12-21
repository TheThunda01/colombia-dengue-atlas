"""Exercise the rendered atlas at a real local or deployed URL with Playwright."""
from __future__ import annotations
import argparse
import csv
from datetime import datetime, timezone
import io
import json
import os
from pathlib import Path
from urllib.parse import urljoin, urlparse
import xml.etree.ElementTree as ET

from playwright.sync_api import sync_playwright

if __package__:
    from .check_week_views import check_week_views
else:
    from check_week_views import check_week_views

ROOT=Path(__file__).resolve().parents[1]
# Use the operating system CA store for Playwright's Node-side link requests.
# Certificate verification remains enabled (also works behind managed proxies).
os.environ.setdefault('NODE_USE_SYSTEM_CA','1')


def run(url: str, channel: str|None, report_name: str, screenshot_dir: str|None=None) -> None:
    url=url.rstrip('/')+'/'
    class Checks(list):
        def append(self, item):
            print('PASS: '+item, flush=True)
            super().append(item)
    checks=Checks();errors=[];failed=[]
    screenshots=Path(screenshot_dir) if screenshot_dir else ROOT/'docs/screenshots'
    screenshots.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True,**({'channel':channel} if channel else {}))
        context=browser.new_context(viewport={'width':1440,'height':1000},device_scale_factor=1,accept_downloads=True,reduced_motion='reduce')
        page=context.new_page()
        page.on('pageerror',lambda error:errors.append(str(error)))
        page.on('response',lambda response:failed.append({'url':response.url,'status':response.status}) if response.status>=400 else None)
        def ready():
            try:
                page.wait_for_function("window.atlasReady === true && document.getElementById('atlas').getAttribute('aria-busy') === 'false'",timeout=45000)
            except Exception:
                print({'page_errors':errors,'http_errors':failed,'visible_error':page.locator('#app-error').inner_text()},flush=True)
                raise
        def select(id,value):
            page.locator('#'+id).select_option(str(value));ready()
        def number(id,value):
            if not page.locator('#'+id).is_visible():
                page.locator('.week-options summary').click()
            page.locator('#'+id).fill(str(value));page.locator('#'+id).press('Tab');ready()
        def downloaded(button):
            with page.expect_download() as event:
                page.locator('#'+button).click()
            download=event.value
            text=Path(download.path()).read_text(encoding='utf-8-sig')
            return list(csv.DictReader(io.StringIO(text))),download.suggested_filename
        response=page.goto(urljoin(url,'explore.html'),wait_until='domcontentloaded');assert response.status==200
        ready();assert page.locator('#kpi-cases').inner_text()=='313,814'
        assert page.locator('#map-container path[data-code]').count()==33
        assert page.locator('#summary-table tbody tr').count()==132
        assert page.locator('#timeline .scatterlayer').count()>0
        assert not page.locator('#app-error').is_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.screenshot(path=str(screenshots/'desktop.png'),full_page=True)
        page.screenshot(path=str(screenshots/'desktop-viewport.png'))
        checks.append('Desktop initial render: 313814 dengue counts, 33 map units, 132 summary rows, two rendered charts, no horizontal overflow')
        rows,name=downloaded('download');assert len(rows)==132
        assert sum(int(r['cases']) for r in rows if r['cases'])==313814
        assert len([r for r in rows if r['department_code']=='11' and r['cases']==''])==4
        assert 'all-2019-2022' in name
        year_bars=page.locator('#annual-availability li')
        assert year_bars.count()==4
        for i,year in enumerate(sorted({r['year'] for r in rows})):
            selected=[r for r in rows if r['year']==year]
            present=sum(int(r['source_present_weeks']) for r in selected)
            expected=sum(int(r['expected_weeks']) for r in selected)
            assert f'{present:,} of {expected:,} cells' in year_bars.nth(i).inner_text()
        checks.append('Annual availability bars agree with the downloaded department-year summaries')
        checks.append('Default summary CSV agrees with table and source totals; Bogota remains blank')
        select('department','05');select('year-end',2020);number('week-start',10);number('week-end',12)
        timeline=page.locator('#timeline')
        assert timeline.evaluate('(el)=>el.data[0].y')==[69,63,59,None,81,54,33]
        assert timeline.locator('.scatterlayer .js-line').count()==2
        assert timeline.evaluate('(el)=>el.layout.shapes.map(s=>s.x0)')==[3]
        assert timeline.locator('.xtick text').all_text_contents()==['2019 W10','2020 W10']
        weekly,_=downloaded('download-weekly')
        assert len(weekly)==6 and page.locator('#kpi-availability').inner_text()=='6 / 6'
        page.locator('#reset').click();ready()
        assert timeline.evaluate('(el)=>el.layout.shapes.length')==0
        checks.append('Filtered seasons have separate lines and a divider, with only six selected weeks in the CSV and coverage')
        # A rate color must retain its meaning as the selected time window changes.
        select('metric','rate')
        rate_legend=page.locator('#map-legend .legend-endpoints').all_text_contents()
        rate_gradient=page.locator('#map-legend .rate-gradient').evaluate('(el)=>getComputedStyle(el).backgroundImage')
        assert rate_gradient!='none'
        assert float(page.locator('#map-legend .legend-endpoints span').last.inner_text().replace(',',''))>0
        select('metric','cases')
        select('department','08');select('year-start',2020);select('year-end',2021);number('week-start',10);number('week-end',20)
        rows,_=downloaded('download');weekly,_=downloaded('download-weekly')
        assert len(rows)==2 and len(weekly)==22 and all(r['department_code']=='08' for r in weekly)
        assert sum(int(r['cases']) for r in rows if r['cases'])==sum(int(r['cases']) for r in weekly if r['cases'])
        assert int(page.locator('#kpi-cases').inner_text().replace(',',''))==sum(int(r['cases']) for r in rows if r['cases'])
        plotted=page.locator('#timeline').evaluate('(el)=>el.data[0].y')
        assert sum(v for v in plotted if v is not None)==sum(int(r['cases']) for r in rows if r['cases'])
        assert page.locator('#seasonal').evaluate('(el)=>el.data.map(t=>t.name)')==['2020','2021']
        select('metric','rate')
        assert 'Mean of yearly' in page.locator('#map-subtitle').inner_text()
        assert page.locator('#map-container circle').count()==0
        assert page.locator('#map-legend .legend-endpoints').all_text_contents()==rate_legend
        assert page.locator('#map-legend .rate-gradient').evaluate('(el)=>getComputedStyle(el).backgroundImage')==rate_gradient
        assert 'Fixed color scale for event 210' in page.locator('#map-legend').inner_text()
        checks.append('Rate legend endpoints and gradient stay fixed after department, year and week filters change')
        for r in rows:
            if r['cases']:assert abs(float(r['cases_per_100k'])-int(r['cases'])/int(r['population_total'])*100000)<1e-9
        saved_url = page.url
        # Exercise both browser responses without changing the user's clipboard.
        page.evaluate("""() => Object.defineProperty(navigator, 'clipboard', {
            configurable: true, value: {writeText: async value => { window.copiedView = value; }}
        })""")
        page.locator('#copy-view').press('Enter')
        page.wait_for_function("document.getElementById('link-status').textContent === 'Link copied.'")
        assert page.evaluate('window.copiedView') == saved_url
        assert page.locator('#manual-copy').is_hidden()
        page.evaluate("""() => { navigator.clipboard.writeText = async () => {
            throw new DOMException('Denied', 'NotAllowedError');
        }; }""")
        page.locator('#copy-view').click()
        fallback = page.locator('#view-url')
        fallback.wait_for(state='visible')
        assert fallback.input_value() == saved_url
        assert fallback.evaluate('(el) => document.activeElement === el && el.selectionStart === 0 && el.selectionEnd === el.value.length')
        select('metric', 'cases')
        assert fallback.is_hidden() and fallback.input_value() == ''
        assert page.locator('#link-status').inner_text() == ''
        page.goto(saved_url, wait_until='domcontentloaded')
        ready()
        assert page.locator('#department').input_value() == '08' and page.locator('#week-start').input_value() == '10'
        assert page.locator('#metric').input_value() == 'rate'
        page.reload(wait_until='domcontentloaded')
        ready()
        assert page.url == saved_url
        checks.append('Copy link preserves selection, supports manual copying and clears stale links when filters change')
        checks.append('Department/year/week/rate filters, persisted URL, timeline and seasonal series agree with both CSV exports and year-specific rate arithmetic')
        page.locator('#map-container path[data-code="11"]').focus();page.keyboard.press('Enter');ready()
        assert page.locator('#department').input_value()=='11' and page.locator('#kpi-cases').inner_text()=='No data'
        assert page.locator('#map-container path[data-code="11"]').evaluate('(el)=>el===document.activeElement')
        assert page.locator('#map-container path[data-code="11"]').get_attribute('aria-pressed')=='true'
        assert 'No source rows' in page.locator('#timeline').inner_text()
        rows,_=downloaded('download');assert all(r['cases']=='' and r['cases_per_100k']=='' for r in rows)
        assert all(int(r['population_total'])>0 for r in rows)
        detail=page.locator('#map-detail')
        assert detail.is_visible() and detail.get_attribute('aria-live')=='polite'
        assert 'Bogotá' in detail.inner_text() and 'No data' in detail.inner_text()
        expected=sum(int(r['expected_weeks']) for r in rows)
        assert f'0 of {expected:,} department-week cells have source rows.' in detail.inner_text()
        assert 'Absent cells remain missing.' in detail.inner_text()
        assert page.locator('#map-container path[data-code="11"]').get_attribute('fill')=='url(#missing)'
        checks.append('Keyboard map selection and Bogota empty state preserve unavailable counts/rates despite available population')
        # Rerendering replaces SVG paths and ranking buttons: keyboard focus must follow.
        for code in ['05','11']:
            button=page.locator(f'#rank-table button[data-code="{code}"]')
            button.focus();page.keyboard.press('Enter');ready()
            assert page.locator('#department').input_value()==code
            assert button.evaluate('(el)=>el===document.activeElement')
            assert button.get_attribute('aria-pressed')=='true'
        assert 'Bogotá' in detail.inner_text() and f'0 of {expected:,}' in detail.inner_text()
        page.locator('#map-container path[data-code="05"]').focus();page.keyboard.press('Space');ready()
        assert page.locator('#department').input_value()=='05'
        assert page.locator('#map-container path[data-code="05"]').evaluate('(el)=>el===document.activeElement')
        assert 'No data' not in detail.inner_text()
        checks.append('Persistent map detail exposes missing-row coverage; map Enter/Space and ranking Enter retain focus after selection')
        page.locator('#reset').click();ready();assert page.locator('#kpi-cases').inner_text()=='313,814'
        select('event','220');assert page.locator('#kpi-cases').inner_text()=='4,461'
        select('department','97');select('year-start',2019);select('year-end',2019)
        assert page.locator('#timeline').evaluate('(el)=>el.data[0].mode')=='lines+markers'
        assert 'markers' in page.locator('#seasonal').evaluate('(el)=>el.data[0].mode')
        checks.append('Severe dengue stays separate; sparse Vaupes observations have point marks even between gaps')
        page.locator('#reset').click();ready();select('department','05');select('year-start',2020);select('year-end',2020);number('week-start',53);number('week-end',53)
        assert page.locator('#timeline').evaluate('(el)=>el.data[0].x.length')==1
        assert page.locator('#timeline .scatterlayer .point').count()>=1
        select('year-end',2019)
        assert page.locator('#download').is_disabled() and 'No periods match' in page.locator('#summary-table').inner_text()
        select('metric','rate');assert 'NaN' not in page.locator('#map-container').inner_html()
        checks.append('Single-week point visible; inverted range shows empty state, disables downloads and never emits NaN map values')
        page.locator('#reset').click();ready();number('week-start',53);number('week-end',53)
        rows,_=downloaded('download');assert {r['year'] for r in rows}=={'2020'}
        checks.append('The week 53 export contains only 2020')
        page.locator('#reset').click();ready()
        page.locator('#map-container path[data-code="05"]').focus()
        page.set_viewport_size({'width':390,'height':844})
        page.wait_for_function("Array.from(document.querySelectorAll('#timeline .xtick text')).map(el=>el.textContent).join(',') === '2019,2020,2021,2022'")
        assert page.locator('#map-container path[data-code="05"]').evaluate('(el)=>el===document.activeElement')
        page.reload(wait_until='domcontentloaded');ready()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert page.locator('#reset').is_visible()
        select('department','13');assert page.locator('#department').input_value()=='13'
        page.locator('#reset').click();ready()
        assert page.locator('#timeline .xtick text').all_text_contents()==['2019','2020','2021','2022']
        select('year-start',2021);select('year-end',2021);number('week-start',10);number('week-end',20)
        assert page.locator('#timeline .xtick text').all_text_contents()==['2021']
        assert page.locator('#timeline').evaluate('(el)=>el.data[0].x')==[f'2021-W{week:02}' for week in range(10,21)]
        page.locator('#reset').click();ready()
        # A collapsed week selector can hide overflow until the last field gains focus.
        page.set_viewport_size({'width':320,'height':844})
        number('week-start',2)
        number('week-end',3)
        page.locator('#week-end').focus()
        # The responsive plots finish their resize after the viewport changes.
        page.wait_for_function("""() => ['timeline', 'seasonal'].every(id => {
            const plot = document.getElementById(id);
            const svg = plot.querySelector('.main-svg');
            return svg && Math.abs(svg.getBoundingClientRect().width - plot.clientWidth) <= 1;
        })""", timeout=5000)
        assert page.locator('#filters').evaluate("""form => {
            const box = form.getBoundingClientRect();
            const fields = form.querySelectorAll('select,input,button,summary');
            return document.documentElement.scrollWidth <= innerWidth
                && form.scrollWidth <= form.clientWidth + 1
                && Array.from(fields).every(field => {
                    const rect = field.getBoundingClientRect();
                    return rect.width > 0 && rect.left >= box.left && rect.right <= box.right;
                });
        }""")
        assert page.locator('#week-start').input_value() == '2'
        assert page.locator('#week-end').input_value() == '3'
        checks.append('At 320px both week fields and the other controls fit inside the expanded filter form')
        page.locator('#reset').click();ready()
        page.set_viewport_size({'width':390,'height':844})
        page.screenshot(path=str(screenshots/'mobile.png'),full_page=True)
        page.screenshot(path=str(screenshots/'mobile-viewport.png'))
        page.locator('#seasonal').scroll_into_view_if_needed();page.screenshot(path=str(screenshots/'mobile-seasonal.png'))
        checks.append('390px mobile portrait: filters/reset work, charts render, no page overflow; screenshots captured')
        checks.append('Mobile timeline labels show years only while retaining weekly data and a label for a partial-year selection')
        page.locator('#rank-table button[data-code="05"]').focus()
        page.set_viewport_size({'width':844,'height':390})
        page.wait_for_function("Array.from(document.querySelectorAll('#timeline .xtick text')).some(el=>el.textContent.includes(' W'))")
        assert page.locator('#rank-table button[data-code="05"]').evaluate('(el)=>el===document.activeElement')
        checks.append('Crossing the 650px chart breakpoint updates time labels without losing focused map paths or ranking buttons')
        page.reload(wait_until='domcontentloaded');ready();assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        checks.append('844px narrow landscape: no page overflow')
        page.set_viewport_size({'width':1440,'height':1000})
        document_pages=['index.html','methods.html','data.html','build-guide.html','tools.html','reasoning.html','glossary.html','figures.html','es.html']
        navigation={};checked_links=set();figure_downloads=set()
        for name in document_pages:
            resp=page.goto(urljoin(url,name),wait_until='domcontentloaded');assert resp.status==200
            assert page.locator('h1').count() == 1, name
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),name
            if name == 'data.html':
                assert page.locator('#snapshot-checks table.table').count() == 1
            if page.locator('main table.table').count():
                page.set_viewport_size({'width': 320, 'height': 844})
                page.wait_for_function("""() => [...document.querySelectorAll('main table.table')]
                    .every(t => (t.scrollWidth > t.clientWidth) === (t.tabIndex === 0))""")
                if name == 'data.html':
                    assert '122,992' in page.locator('main').inner_text()
                    table = page.locator('#snapshot-checks table')
                    assert table.evaluate('t => t.tabIndex === 0')
                    table.focus()
                    page.keyboard.press('ArrowRight')
                    page.wait_for_function("document.querySelector('#snapshot-checks table').scrollLeft > 0")
                page.set_viewport_size({'width': 1440, 'height': 1000})
                page.wait_for_function("""() => [...document.querySelectorAll('main table.table')]
                    .every(t => (t.scrollWidth > t.clientWidth) === (t.tabIndex === 0))""")
            if name in ['index.html','figures.html']:
                page.wait_for_function("Array.from(document.querySelectorAll('img')).every(i=>i.complete&&i.naturalWidth>0)")
                page.screenshot(path=str(screenshots/('overview.png' if name=='index.html' else 'figures.png')),full_page=True)
            # Validate local navigation/assets linked from each main page.
            links=page.locator('a[href]').evaluate_all('(links)=>links.map(a=>a.href)')
            navigation[name]={target.split('#')[0] for target in links if target.startswith(url)}
            for target in set(links):
                if target.startswith(url) and '#' not in target and target not in checked_links:
                    response=context.request.head(target)
                    assert response.status==200,(target,response.status)
                    checked_links.add(target)
                # Check actual exported bytes, not only a successful HTML fallback.
                suffix=Path(urlparse(target).path).suffix.lower()
                if target.startswith(urljoin(url,'figures/')) and suffix in {'.svg','.png','.pdf'} and target not in figure_downloads:
                    response=context.request.get(target);assert response.status==200
                    content=response.body();assert content,target
                    if suffix=='.svg':assert ET.fromstring(content).tag.endswith('svg'),target
                    if suffix=='.png':assert content.startswith(b'\x89PNG\r\n\x1a\n'),target
                    if suffix=='.pdf':assert content.startswith(b'%PDF-'),target
                    figure_downloads.add(target)
            if name=='figures.html':
                assert {Path(urlparse(target).path).suffix.lower() for target in links if target.startswith(urljoin(url,'figures/'))}>={'.svg','.png','.pdf'}
            if name not in ['index.html','methods.html','data.html']:
                page.set_viewport_size({'width':390,'height':844})
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),name
                # Very long full-page captures can repeat tiles; use readable viewports for the guide.
                page.screenshot(path=str(screenshots/(name.replace('.html','')+'-mobile.png')),full_page=name!='build-guide.html')
                if name=='build-guide.html':
                    page.locator('pre').filter(has_text='export function selectedRows').scroll_into_view_if_needed()
                    page.screenshot(path=str(screenshots/'build-guide-code-mobile.png'))
                page.set_viewport_size({'width':1440,'height':1000})
        checks.append('Scrollable tables enter the tab order as needed and the snapshot table supports arrow keys')
        checks.append('Documentation links return 200 and the snapshot table and exported figures load')
        # Every documentation page must be discoverable from the overview, not just exist.
        reachable={urljoin(url,'index.html')};pending=['index.html']
        while pending:
            current=pending.pop()
            for target in navigation[current]:
                child=next((name for name in document_pages if urljoin(url,name)==target),None)
                if child and target not in reachable:
                    reachable.add(target);pending.append(child)
        assert {urljoin(url,name) for name in document_pages}<=reachable
        checks.append('Build guide, tools, reasoning, glossary and figures load without desktop/mobile overflow and are reachable through site navigation')
        checks.append('Figure download links serve valid nonempty SVG, PNG and PDF files')
        # Follow the public-health entry points from the rendered homepage.
        page.goto(urljoin(url, 'index.html'))
        comparison = page.locator('.overview-table')
        assert comparison.locator('thead th').all_inner_texts() == ['Measure', 'Antioquia', 'Bogotá D.C.']
        expected_rows = [
            ['Weeks with records', '52 of 52', '0 of 52'],
            ['Recorded cases', '4,980', 'Unavailable'],
            ['Total residents', '6,518,070', '7,533,202'],
            ['Cases per 100,000 residents', '76.4', 'Unavailable'],
        ]
        table_rows = comparison.locator('tbody tr')
        assert table_rows.count() == len(expected_rows)
        for row, values in zip(table_rows.all(), expected_rows, strict=True):
            assert row.locator('th, td').all_inner_texts() == values
        assert page.locator('.overview-map svg').get_attribute('role') == 'img'
        page.get_by_role('link', name='Explore Antioquia in 2019').click()
        ready()
        assert page.locator('#kpi-cases').inner_text() == '4,980'
        assert page.locator('#kpi-availability').inner_text() == '52 / 52'
        assert page.locator('#kpi-rate').inner_text() == '76.4'
        assert '6,518,070' in page.locator('#rate-calculation').inner_text()
        assert '2019-W23, 2019-W27' in page.locator('#time-description').inner_text()
        label = page.locator('#map-container path[data-code="05"]').get_attribute('aria-label')
        assert '76.4 per 100,000 residents' in label and 'mean' not in label
        page.screenshot(path=str(screenshots / 'antioquia-2019-desktop.png'))
        page.set_viewport_size({'width': 390, 'height': 844})
        page.locator('.example-links').get_by_role('link', name='Bogotá').click()
        ready()
        assert page.locator('#kpi-cases').inner_text() == 'No data'
        assert page.locator('#kpi-availability').inner_text() == '0 / 52'
        assert page.locator('#kpi-rate').inner_text() == 'No data'
        assert page.locator('.example-links a[aria-current]').inner_text() == 'Bogotá'
        assert '7,533,202' in page.locator('#rate-calculation').inner_text()
        assert 'rate is unknown' in page.locator('#rate-calculation').inner_text()
        assert 'No data for this selection' in page.locator('#map-container path[data-code="11"]').get_attribute('aria-label')
        page.evaluate("window.scrollTo({top: 0, behavior: 'instant'})")
        page.screenshot(path=str(screenshots / 'bogota-2019-mobile.png'))
        exported, _ = downloaded('download')
        assert len(exported) == 1 and exported[0]['cases'] == '' and exported[0]['cases_per_100k'] == ''
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        checks.append('Worked comparison opens both saved views, preserves missing Bogotá values in CSV, and fits mobile portrait')
        # Follow both examples from the Spanish entry page with the same public filters.
        page.goto(urljoin(url, 'index.html'))
        page.get_by_role('link', name='Lea la guía en español').click()
        assert page.locator('html').get_attribute('lang').split('-')[0] == 'es'
        spanish_url = page.url
        assert urlparse(spanish_url).path.endswith('/es.html')
        annual_counts = page.locator('main table tbody tr td:last-child').all_inner_texts()
        assert annual_counts == ['122.992', '76.220', '49.174', '65.428']
        for place, code, cases, weeks, rate in [
            ('Antioquia', '05', '4,980', '52 / 52', '76.4'),
            ('Bogotá', '11', 'No data', '0 / 52', 'No data'),
        ]:
            page.goto(spanish_url)
            page.get_by_role('link', name=f'Ver {place} en 2019').click()
            ready()
            assert page.locator('#department').input_value() == code
            assert page.locator('#kpi-cases').inner_text() == cases
            assert page.locator('#kpi-availability').inner_text() == weeks
            assert page.locator('#kpi-rate').inner_text() == rate
        checks.append('Spanish overview shows the four mapped totals and links to the two matching 2019 selections')
        check_week_views(page, context, url, checks)
        # Verify a visible failure state using a separate page with deliberate network failure.
        offline=context.new_page();offline.route('**/data/atlas.json',lambda route:route.abort())
        offline.goto(urljoin(url,'explore.html'),wait_until='domcontentloaded');offline.locator('#app-error').wait_for(state='visible')
        assert 'could not load' in offline.locator('#app-error').inner_text()
        offline.close();checks.append('Data-load failure produces an informative visible fallback')
        assert not errors,errors
        assert not failed,failed
        browser.close()
    report={'checked_at_utc':datetime.now(timezone.utc).isoformat(),'url':url,'browser_channel':channel or 'chromium',
            'checks':checks,'page_errors':errors,'http_errors':failed,'passed':True,
            'visual_review':'Screenshots require separate visual review. The November 2026 review in reports/visual-guide-review-2026-11-02.md applies to that earlier build.'}
    (ROOT/'reports'/report_name).write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url',default='http://127.0.0.1:4200/')
    parser.add_argument('--channel',default='msedge')
    parser.add_argument('--report',default='browser_local.json')
    parser.add_argument('--screenshots-dir',default=None)
    args=parser.parse_args();run(args.url,None if args.channel=='chromium' else args.channel,args.report,args.screenshots_dir)

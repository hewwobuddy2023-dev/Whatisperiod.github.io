"""Headless Chromium smoke: routes local extracted files through a virtual origin."""
import argparse,mimetypes
from pathlib import Path
from urllib.parse import urlparse,unquote
from playwright.sync_api import sync_playwright
p=argparse.ArgumentParser();p.add_argument('root');p.add_argument('--browser',default='/usr/bin/chromium');a=p.parse_args();root=Path(a.root).resolve()
with sync_playwright() as w:
 b=w.chromium.launch(executable_path=a.browser,args=['--no-sandbox']);page=b.new_page(viewport={'width':390,'height':844},accept_downloads=True);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 def route(r):
  p=(root/unquote(urlparse(r.request.url).path).lstrip('/')).resolve()
  if not p.is_relative_to(root) or not p.is_file():r.fulfill(status=404,body='Not found');return
  r.fulfill(status=200,body=p.read_bytes(),content_type=mimetypes.guess_type(str(p))[0] or 'application/octet-stream')
 page.route('https://catalog.test/**',route);page.goto('https://catalog.test/Sound_Catalog.html');page.wait_for_selector('.item');assert page.locator('#count').inner_text()=='84 sounds';assert page.evaluate('document.documentElement.scrollWidth<=innerWidth');page.locator('#search').fill('Rubber diode');assert page.locator('#count').inner_text()=='1 sounds';page.locator('.controls button').first.click();page.wait_for_function('document.querySelector("audio").currentTime > 0.05',timeout=10000);page.locator('.controls select').first.select_option('Fire');page.locator('#rated').select_option('Fire');assert page.locator('#count').inner_text()=='1 sounds';page.reload();page.locator('#search').fill('Rubber diode');assert page.locator('.controls select').first.input_value()=='Fire';page.locator('.controls select').first.select_option('Unrated');page.locator('#kit').select_option('Legacy');page.locator('#search').fill('');assert int(page.locator('#count').inner_text().split()[0])>300;assert not errors,errors;page.screenshot(path=str(root.parent/'catalog-mobile.png'));b.close()
 print('PASS: routed catalog 390px layout, search, WAV playback clock, rating filter, persistence, legacy browsing, no page errors')

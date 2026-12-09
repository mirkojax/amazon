"""Build campaigns.ics (Amazon Campaigns calendar) from the dashboard's product_campaigns.json.
Usage: python3 build_ics.py product_campaigns.json accepted.json campaigns.ics
Includes every scheduled launch of a confirmed brand deal that is not accepted yet,
from 3 days ago onward, each with an alert 5 minutes before."""
import json, sys, datetime
rows = json.load(open(sys.argv[1]))
acc = set(json.load(open(sys.argv[2])))
now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
def esc(s): return str(s).replace('\\', '\\\\').replace(';', r'\;').replace(',', r'\,').replace('\n', r'\n')
def fold(line):
    b = line.encode(); out = []
    while len(b) > 73:
        cut = 73
        while (b[cut] & 0xC0) == 0x80: cut -= 1
        out.append(b[:cut].decode()); b = b[cut:]
    out.append(b.decode()); return '\r\n '.join(out)
F = '%Y%m%dT%H%M%SZ'
L = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Mirkojax Money Maker//Amazon Campaigns//EN', 'CALSCALE:GREGORIAN', 'METHOD:PUBLISH',
     'X-WR-CALNAME:Amazon Campaigns', 'X-WR-TIMEZONE:America/New_York', 'REFRESH-INTERVAL;VALUE=DURATION:PT1H', 'X-PUBLISHED-TTL:PT1H']
n = 0
for r in rows:
    ns = r.get('next_start')
    if not ns or r.get('asin') in acc: continue
    st = datetime.datetime.strptime(ns[:16].replace('T', ' '), '%Y-%m-%d %H:%M')
    if st < now - datetime.timedelta(days=3): continue
    url = 'https://www.amazon.com/dp/' + r['asin']
    title = 'Goes live: ' + ((r.get('brand') or '') + ' – ' if r.get('brand') else '') + str(r.get('title') or r['asin'])[:60]
    desc = ('%s%% CC · ' % r['next_cc'] if r.get('next_cc') is not None else '') + ('%s places left · ' % r['next_spots'] if r.get('next_spots') is not None else '') + 'ASIN ' + r['asin'] + '\nProduct: ' + url
    L += ['BEGIN:VEVENT', 'UID:' + r['asin'] + '@mirkojax-campaigns', 'DTSTAMP:' + now.strftime(F), 'DTSTART:' + st.strftime(F),
          'DTEND:' + (st + datetime.timedelta(minutes=15)).strftime(F), fold('SUMMARY:' + esc(title)), fold('DESCRIPTION:' + esc(desc)), fold('URL:' + url),
          'BEGIN:VALARM', 'ACTION:DISPLAY', fold('DESCRIPTION:' + esc('In 5 min: ' + title)), 'TRIGGER:-PT5M', 'END:VALARM', 'END:VEVENT']
    n += 1
L.append('END:VCALENDAR')
open(sys.argv[3], 'w', newline='').write('\r\n'.join(L) + '\r\n')
print(n, 'events')

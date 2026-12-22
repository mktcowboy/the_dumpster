"""Print the items of every pane (newest edition first, or only edition YYYYMMDD if given) for editorial review."""
import re, html, sys
s = open(sys.argv[1]).read(); only = sys.argv[2] if len(sys.argv) > 2 else None
for ed, k, body in re.findall(r'<div class="pane" id="p-(\d+)-(\w+)">(.*?)(?=<div class="pane"|</section>)', s, re.S):
    if k == 'glance' or (only and ed != only): continue
    print('=====', ed, k)
    for m in re.finditer(r'<h4 class="cat">(.*?)</h4>|<h4>(\d+)\. <a href="(.*?)">(.*?)</a></h4><p class="summary">(.*?)</p><p class="meta">(.*?) · .*?</p>', body):
        if m.group(1): print('##', m.group(1))
        else: print(m.group(2), html.unescape(m.group(4))[:110], '|', html.unescape(m.group(6)), '|', m.group(3).replace('&amp;', '&'))

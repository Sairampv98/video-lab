"""Turn a saved HTML page into plain text (keeps code/pre blocks and list breaks). Usage: html2txt.py in.html out.txt"""
import re, html, sys
src, dst = sys.argv[1], sys.argv[2]
t = open(src, encoding='utf-8', errors='replace').read()
t = re.sub(r'<(script|style)\b.*?</\1>', '', t, flags=re.S | re.I)
t = re.sub(r'<br\s*/?>|</(p|div|li|h[1-6]|tr|pre|table|section|ul|ol)>', '\n', t, flags=re.I)
t = re.sub(r'<(td|th)[^>]*>', ' | ', t, flags=re.I)
t = re.sub(r'<a [^>]*href="([^"]+)"[^>]*>', r' [\1] ', t, flags=re.I)
t = re.sub(r'<[^>]+>', '', t)
t = html.unescape(t)
t = re.sub(r'[ \t]+', ' ', t)
t = re.sub(r'\n\s*\n+', '\n\n', t)
open(dst, 'w', encoding='utf-8').write(t.strip() + '\n')
print(dst, len(t))

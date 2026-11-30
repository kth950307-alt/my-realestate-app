#!/usr/bin/env python3
"""naver-extract.html 를 _bmk.js 하나로 다시 만든다.

북마크 버튼 코드는 _bmk.js 파일 하나에만 있다.
이 스크립트를 돌리면 HTML 안의 버튼 링크(href)와 '코드 복사하기' 칸이 _bmk.js 내용으로 채워진다.
  python3 build-naver-extract.py
"""
import re
import pathlib

repo = pathlib.Path(__file__).resolve().parent
html = (repo / 'naver-extract.html').read_text(encoding='utf-8')
code = (repo / '_bmk.js').read_text(encoding='utf-8').strip()

# 1) title tag
html = html.replace(
    '<div class="tag">우리부동산 김소장 전용 도구</div>',
    '<div class="tag">우리부동산 김소장 전용 도구 · v2 (2026.11.30 신버전 대응)</div>')

# 2) the draggable button
html = re.sub(r'    <a class="drop" id="bmk".*?</a>',
              '    <a class="drop" id="bmk" href="#" draggable="true">📌 네이버 매물 추출 v2</a>',
              html, count=1, flags=re.S)

# 3) hint + warning under the button
html = re.sub(r'    <p class="drophint">.*?</p>\n(    <div class="warn">.*?</div>\n)?',
              '    <p class="drophint">▲ 이 <b>v2 버튼</b>을 마우스로 잡아서, 화면 맨 위 <b>즐겨찾기(북마크) 바</b>에 끌어다 놓으세요</p>\n'
              '    <div class="warn">\n'
              '      <b>예전에 받은 버튼이 이미 있다면</b>, 그 버튼을 <b>오른쪽 클릭 → 삭제</b>로 지운 뒤 이 v2 버튼을 새로 끌어다 놓아 주세요. '
              '예전 버튼은 네이버가 화면을 바꾸면서 동작하지 않습니다.\n'
              '    </div>\n',
              html, count=1, flags=re.S)

html = html.replace(
    '<p class="note">설치 후 즐겨찾기 바에 <b>📌 네이버 매물 추출하기</b> 라는 버튼이 하나 생깁니다. 그게 매일 쓰는 버튼입니다.</p>',
    '<p class="note">설치 후 즐겨찾기 바에 <b>📌 네이버 매물 추출 v2</b> 라는 버튼이 하나 생깁니다. 그게 매일 쓰는 버튼입니다.</p>')

# 4) troubleshooting row
if '예전 버튼이 안 먹어요' not in html:
    html = html.replace(
        '<tr><th>“목록을 찾지 못했어요”</th>',
        '<tr><th>예전 버튼이 안 먹어요</th><td>네이버가 화면을 새로 바꿔서 예전 버튼은 동작하지 않습니다. 즐겨찾기 바의 예전 버튼을 <b>오른쪽 클릭 → 삭제</b>하고, 위 <b>v2 초록 버튼</b>을 다시 끌어다 놓으세요.</td></tr>\n'
        '      <tr><th>“목록을 찾지 못했어요”</th>', 1)

# 5) '코드 복사하기' 칸은 스크립트가 채운다
html = re.sub(r'(<textarea id="codebox" readonly>).*?(</textarea>)', r'\1\2', html, flags=re.S)

# 6) tail: single source of truth + page behaviour
tail = '''<script type="text/plain" id="bmksrc">
''' + code + '''
</script>
<script>
(function(){
  var src = document.getElementById('bmksrc').textContent.trim();
  var code = 'javascript:' + src;
  var box = document.getElementById('codebox');
  box.value = src;
  var a = document.getElementById('bmk');
  a.setAttribute('href', code);
  a.addEventListener('dragstart', function(){ a.style.outline = '0'; });
  a.addEventListener('click', function(e){
    e.preventDefault();
    alert('여기서 그냥 누르면 동작하지 않아요.\\n\\n이 초록 버튼을 마우스로 잡아서 화면 맨 위 즐겨찾기(북마크) 바에 끌어다 놓아 주세요.');
  });
  var cbtn = document.getElementById('copybtn');
  cbtn.addEventListener('click', function(){
    box.select();
    var done = function(){
      cbtn.textContent = '복사됐습니다 ✓';
      setTimeout(function(){ cbtn.textContent = '코드 복사하기'; }, 2500);
    };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(code).then(done, function(){ document.execCommand('copy'); done(); });
    } else {
      document.execCommand('copy'); done();
    }
  });
  var note = document.getElementById('chipnote');
  document.getElementById('chips').addEventListener('click', function(e){
    var b = e.target.closest('.chip');
    if (!b) return;
    var t = b.getAttribute('data-dong');
    var say = function(ok){
      note.textContent = ok ? ('“' + t + '” 복사됐습니다. 네이버 부동산 검색창에 붙여넣고 Enter 하세요.') : ('“' + t + '” 를 검색창에 직접 입력해 주세요.');
      if (ok) note.classList.add('ok');
      b.classList.add('on');
      setTimeout(function(){ b.classList.remove('on'); }, 1200);
    };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(t).then(function(){ say(true); }, function(){ say(false); });
    } else { say(false); }
  });
})();
</script>
</body>
</html>
'''

cut = html.find('<script type="text/plain" id="bmksrc">')
if cut < 0:
    cut = html.rindex('<script>')
html = html[:cut] + tail

(repo / 'naver-extract.html').write_text(html, encoding='utf-8')
print('built: html', len(html), 'chars / code', len(code), 'chars')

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

VER = 'v3'
TAG = '우리부동산 김소장 전용 도구 · v3 (2026.12.01 · 동·좌표·중복 정리판)'

# 1) title tag
html = re.sub(r'<div class="tag">.*?</div>',
              '<div class="tag">' + TAG + '</div>',
              html, count=1, flags=re.S)

# 2) the draggable button
html = re.sub(r'    <a class="drop" id="bmk".*?</a>',
              '    <a class="drop" id="bmk" href="#" draggable="true">📌 네이버 매물 추출 ' + VER + '</a>',
              html, count=1, flags=re.S)

# 3) hint + warning under the button
html = re.sub(r'    <p class="drophint">.*?</p>\n(    <div class="warn">.*?</div>\n)?',
              '    <p class="drophint">▲ 이 <b>' + VER + ' 버튼</b>을 마우스로 잡아서, 화면 맨 위 <b>즐겨찾기(북마크) 바</b>에 끌어다 놓으세요</p>\n'
              '    <div class="warn">\n'
              '      <b>예전에 받은 버튼이 이미 있다면</b>, 그 버튼을 <b>오른쪽 클릭 → 삭제</b>로 지운 뒤 이 ' + VER + ' 버튼을 새로 끌어다 놓아 주세요. '
              '예전 버튼은 동네 이름·좌표를 잘못 읽습니다.\n'
              '    </div>\n',
              html, count=1, flags=re.S)

html = re.sub(r'<p class="note">설치 후 즐겨찾기 바에 .*?</p>',
              '<p class="note">설치 후 즐겨찾기 바에 <b>📌 네이버 매물 추출 ' + VER + '</b> 라는 버튼이 하나 생깁니다. 그게 매일 쓰는 버튼입니다.</p>',
              html, count=1, flags=re.S)

# 4) troubleshooting rows
html = re.sub(r'<tr><th>(예전 버튼이 안 먹어요|예전 버튼|버튼이 안 먹어요)</th><td>.*?</td></tr>',
              '<tr><th>예전 버튼이 안 먹어요</th><td>네이버가 화면을 새로 바꿔서 예전 버튼은 동작하지 않습니다. 즐겨찾기 바의 예전 버튼을 <b>오른쪽 클릭 → 삭제</b>하고, 위 <b>' + VER + ' 초록 버튼</b>을 다시 끌어다 놓으세요.</td></tr>',
              html, count=1, flags=re.S)
if '좌표 없음 · 직접 입력' not in html:
    html = html.replace(
        '<tr><th>“목록을 찾지 못했어요”</th>',
        '<tr><th>“좌표 없음 · 직접 입력” 이라고 나와요</th><td>네이버가 그 매물의 위치정보(위도·경도)를 아예 주지 않는 매물입니다. '
        '전체의 10% 정도가 그렇고, 고장이 아니라 네이버에 그 매물 위치값이 없는 것입니다. 그 줄은 옆의 🏠 버튼으로 네이버 매물을 열어 '
        '<b>지번 칸에 직접</b> 적어 주세요.</td></tr>\n      <tr><th>“목록을 찾지 못했어요”</th>', 1)

# 4-1) 칸 설명·주의 문구
html = html.replace(
    '<tr><th>동 · 매물명 · 용도</th><td>석남동 · 공장 · 공장/창고</td></tr>',
    '<tr><th>동</th><td>법정동 (예: 석남동) — 네이버 주소 칸에서 그대로 읽기 때문에 “렌트프리” 같은 설명 말이 섞이지 않습니다</td></tr>\n'
    '      <tr><th>주소</th><td>동까지 주소 (예: 인천시 서해구 석남동) — 위치정보가 없는 매물도 이 칸으로 찾을 수 있습니다</td></tr>\n'
    '      <tr><th>매물명 · 용도</th><td>공장 · 공장/창고</td></tr>')
html = re.sub(r'<p class="note">같은 매물을 여러 중개사가 올린 경우에는 .*?</p>',
              '<p class="note">같은 자리에서 가격·면적까지 같은 물건을 여러 중개사가 올린 경우에는 <b>한 줄로 합쳐지고</b> 중개사 이름만 이어 붙습니다. '
              '네이버가 위치정보(위도·경도)를 주지 않는 매물은 그 칸을 비우고 <b>주소</b> 칸을 대신 채워 둡니다.</p>',
              html, count=1, flags=re.S)

# 5) '코드 복사하기' 칸은 스크립트가 채운다
html = re.sub(r'(<textarea id="codebox" readonly>).*?(</textarea>)', r'\1\2', html, flags=re.S)

# 6) tail: single source of truth + page behaviour
tail = '''<script type="text/plain" id="bmksrc">
''' + code + '''</script>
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

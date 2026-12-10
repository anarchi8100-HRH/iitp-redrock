// 기관장 말씀자료 도구 사용 안내 영상 — 화면 녹화(CDP screencast) + 모션 오버레이
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const TOOL = process.argv[2];               // 01_도구 폴더
const OUT = process.argv[3];                // 프레임 출력 폴더
const ONLY = process.argv[4] || 'all';      // intro|overview|app|rules|outro|all
const SPEED = Number(process.env.SPEED || 1);
const RECORD = process.env.NOREC ? false : true;
const WORK = __dirname;
const OVERLAY = fs.readFileSync(path.join(WORK, 'overlay.js'), 'utf8');

const sleep = (ms) => new Promise((r) => setTimeout(r, ms * SPEED));
const readMs = (t) => Math.round(1250 + [...t.replace(/\s/g, '')].length * 92);

async function record(ctx, page, name, fn) {
  const dir = path.join(OUT, name);
  fs.rmSync(dir, { recursive: true, force: true });
  fs.mkdirSync(dir, { recursive: true });
  const frames = [];
  let cdp;
  const t0 = Date.now() / 1000;
  if (RECORD) {
    cdp = await ctx.newCDPSession(page);
    cdp.on('Page.screencastFrame', (f) => {
      const file = path.join(dir, String(frames.length).padStart(6, '0') + '.jpg');
      fs.writeFileSync(file, Buffer.from(f.data, 'base64'));
      frames.push({ file, t: f.metadata.timestamp });
      cdp.send('Page.screencastFrameAck', { sessionId: f.sessionId }).catch(() => {});
    });
    await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 92, maxWidth: 1920, maxHeight: 1080, everyNthFrame: 1 });
  }
  await fn();
  const t1 = Date.now() / 1000;
  if (RECORD) {
    await cdp.send('Page.stopScreencast');
    await new Promise((r) => setTimeout(r, 300));
    // ffconcat: 각 프레임을 다음 프레임 시각까지 유지
    let lines = ['ffconcat version 1.0'];
    for (let i = 0; i < frames.length; i++) {
      const start = i === 0 ? t0 : frames[i].t;
      const end = i + 1 < frames.length ? frames[i + 1].t : t1;
      const d = Math.max(0.001, end - start);
      lines.push(`file '${frames[i].file}'`, `duration ${d.toFixed(4)}`);
    }
    lines.push(`file '${frames[frames.length - 1].file}'`);
    fs.writeFileSync(path.join(dir, 'list.txt'), lines.join('\n') + '\n');
  }
  console.log(`[${name}] ${(t1 - t0).toFixed(1)}s, ${frames.length} frames`);
}

(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1.5, acceptDownloads: true });
  const page = await ctx.newPage();
  page.on('dialog', (d) => d.accept());
  page.on('pageerror', (e) => console.log('pageerror', e.message));
  const want = (n) => ONLY === 'all' || ONLY.split(',').includes(n);

  // ---------- 장면 페이지 ----------
  const scene = async (id, ms) => {
    await page.goto('file://' + path.join(WORK, 'scenes.html') + '?s=' + id);
    await page.evaluate(() => document.fonts.ready);
    await record(ctx, page, id, () => sleep(ms));
  };
  if (want('intro')) await scene('intro', 9000);
  if (want('overview')) await scene('overview', 14000);

  // ---------- 도구 시연 ----------
  if (want('app')) {
    await page.goto('file://' + path.join(TOOL, 'index.html'));
    await page.evaluate(() => { try { localStorage.clear(); } catch (e) {} });
    await page.reload();
    await page.addScriptTag({ content: OVERLAY });
    await page.evaluate(() => document.fonts.ready);
    await page.evaluate(() => { document.documentElement.style.scrollBehavior = 'auto'; });

    const ov = (fn, ...a) => page.evaluate(([fn, a]) => window.__ov[fn](...a), [fn, a]);
    const cap = async (m, s, extra = 0) => { await ov('caption', m, s || ''); await sleep(readMs(m + (s || '')) + extra); };
    const capNoWait = (m, s) => ov('caption', m, s || '');
    const rect = (sel) => page.locator(sel).first().evaluate((e) => { const r = e.getBoundingClientRect(); return { x: r.x, y: r.y, w: r.width, h: r.height }; });
    const scrollTo = async (sel, top = 120) => {
      const y = await page.locator(sel).first().evaluate((e, top) => e.getBoundingClientRect().top + window.scrollY - top, top);
      await page.evaluate((y) => window.scrollTo({ top: Math.max(0, y), behavior: 'smooth' }), y);
      await sleep(1000);
    };
    const scrollTop = async () => { await page.evaluate(() => window.scrollTo({ top: 0, behavior: 'smooth' })); await sleep(900); };
    const spot = async (sel, pad) => { if (!sel) return ov('spot', null); await ov('spot', await rect(sel), pad ?? 8); };
    const spotRect = (r, pad) => ov('spot', r, pad ?? 8);
    const moveTo = async (sel, ms = 750) => {
      const r = await rect(sel);
      await ov('move', r.x + Math.min(r.w / 2, 60), r.y + r.h / 2, ms);
      await sleep(ms + 120);
    };
    const click = async (sel, ms) => {
      await moveTo(sel, ms);
      await ov('ripple');
      await page.locator(sel).first().click({ noWaitAfter: true });
      await sleep(350);
    };
    const type = async (sel, text, delay = 55) => {
      await click(sel, 550);
      await page.locator(sel).first().pressSequentially(text, { delay: delay * SPEED });
      await sleep(250);
    };
    const fill = async (sel, text) => { await moveTo(sel, 380); await ov('ripple'); await page.locator(sel).first().fill(text); await sleep(220); };
    const unionRect = async (sels) => {
      const rs = await Promise.all(sels.map(rect));
      const x = Math.min(...rs.map((r) => r.x)), y = Math.min(...rs.map((r) => r.y));
      const x2 = Math.max(...rs.map((r) => r.x + r.w)), y2 = Math.max(...rs.map((r) => r.y + r.h));
      return { x, y, w: x2 - x, h: y2 - y };
    };
    const fieldBox = (id) => `xpath=//*[@id="${id}"]/ancestor::*[contains(concat(" ",normalize-space(@class)," ")," field ") or self::label][1]`;

    await record(ctx, page, 'app', async () => {
      await sleep(600);
      await cap('01_도구 폴더의 index.html을 크롬 또는 엣지로 열면 바로 시작합니다', '설치 프로그램이 없고, 원고는 브라우저 안에서만 처리됩니다');
      await spot('[role=tablist], .tabs, #tabbtn-1', 10).catch(() => {});
      await spotRect(await unionRect(['#tabbtn-1', '#tabbtn-5']), 10);
      await cap('위쪽 탭 5개가 작업 순서입니다', '01 행사정보 입력 → 02 초안 작성 → 03 원고 확인·수정 → 04 검사 도구 → 05 최종 원고');
      await spot(null);

      // ===== 01 행사정보 입력 =====
      await ov('step', '01', '행사정보 입력');
      await scrollTo('#planFile', 150).catch(() => {});
      const planBox = await page.locator('#planFile').evaluate((e) => { const b = e.closest('label,div') || e; const r = b.getBoundingClientRect(); return { x: r.x, y: r.y, w: r.width, h: r.height }; }).catch(() => null);
      await spot('xpath=//*[@id="planFile"]/ancestor::div[1]', 8).catch(() => planBox && spotRect(planBox));
      await cap('행사 계획안(hwpx·docx·txt·md)을 첨부하면 빈 칸이 자동으로 채워집니다', '첨부는 선택 사항입니다. 이 영상에서는 직접 입력합니다');
      await spot(null);
      await scrollTo('#f_event', 150);
      await capNoWait('행사명·주최·일시·장소·청중 등 행사 정보를 입력합니다', '* 표시(행사명·발화자 직함·말씀 유형)는 필수 항목입니다');
      await type('#f_event', '2027 AI·ICT 기술전망 컨퍼런스');
      await fill('#f_host', '과학기술정보통신부 · 정보통신기획평가원');
      await fill('#f_date', '2026년 12월 2일 오후 2시');
      await fill('#f_place', '서울 코엑스 3층');
      await fill('#f_audience', '산학연 AI 연구자와 기업 관계자');
      await fill('#f_org', '정보통신기획평가원장');
      await sleep(1200);
      await spot('#f_name', 6);
      await moveTo('#f_name', 500);
      await cap('발화자 성명을 비워 두면 원고에 ○○○(확인 필요)로 남습니다', '확인되지 않은 정보는 지어내지 않고 빈칸으로 남기는 것이 원칙입니다');
      await spot(null);
      await scrollTo('#f_type', 160);
      await spotRect(await unionRect(['#f_type', '#f_min']), 10);
      await moveTo('#f_min', 600);
      await ov('ripple');
      await page.selectOption('#f_min', '5');
      await sleep(400);
      await cap('말씀 유형과 목표 발표시간을 고릅니다', '분당 280자(공백 제외) 기준 — 5분이면 목표 1,400자, 1,120~1,400자가 충족 구간');
      await spot(null);
      await fill('#f_purpose', '컨퍼런스 개회를 선언하고 참여를 당부한다');
      await moveTo('#f_role', 400); await ov('ripple'); await page.selectOption('#f_role', '개회 선언'); await sleep(300);
      await scrollTo('#f_fill', 200);
      await click('#f_fill');
      await spot(fieldBox('f_fill'), 6).catch(() => spot('#f_fill', 10));
      await cap('「목표 글자수까지 채우기」를 켜면 문단 성격에 맞는 문장을 덧붙여 분량을 맞춥니다');
      await spot(null);
      await type('#f_msg', 'AI 경쟁력은 결국 사람과 데이터를 잇는 현장에서 갈립니다', 45);
      await spotRect(await unionRect(['#f_prog', '#f_fig']), 10);
      await cap('정책·사업명과 대표 수치는 공식자료로 확인한 것만 넣습니다', '확인 전이라면 비워 두세요. 초안에 [확인 필요]로 표시됩니다');
      await spot(null);

      // ===== 02 초안 작성 =====
      await scrollTop();
      await click('#tabbtn-2', 700);
      await ov('step', '02', '초안 작성');
      await sleep(500);
      await click('#genBtn', 600);
      await sleep(500);
      await scrollTo('#draftOut', 110);
      const sum = await page.locator('#draftOut').evaluate((e) => { const r = e.firstElementChild.getBoundingClientRect(); return { x: r.x, y: r.y, w: r.width, h: r.height }; });
      await spotRect(sum, 8);
      await cap('「초안 만들기」를 누르면 말씀 유형에 맞는 문단 구성으로 초안이 바로 만들어집니다', '개회사 7문단 · 목표 1,400자 중 1,366자 작성');
      await spot(null);
      await scrollTo('xpath=//*[@id="draftOut"]//*[contains(text(),"문단 배분")]', 90);
      const tbl = await page.locator('#draftOut table').nth(1).evaluate((e) => { const r = e.getBoundingClientRect(); return { x: r.x, y: r.y, w: r.width, h: Math.min(r.height, 430) }; });
      await spotRect(tbl, 6);
      await cap('문단별 문장기능과 목표 글자 수, 채움률을 표로 보여 줍니다');
      await spot(null);
      await scrollTo('xpath=//*[@id="draftOut"]//*[normalize-space(text())="초안"]', 90);
      await capNoWait('아래에는 문단별 초안이 이어집니다', '색이 칠해진 머리 칸은 문단 이름과 기능, 흰 칸은 실제로 읽을 원고입니다');
      await sleep(2600);
      await page.evaluate(() => window.scrollBy({ top: 900, behavior: 'smooth' })); await sleep(2200);
      await scrollTo('xpath=(//*[@id="draftOut"]//*[contains(text(),"[확인 필요]로 남긴 자리")])[1]/..', 150).catch(() => {});
      await spot('xpath=(//*[@id="draftOut"]//*[contains(text(),"[확인 필요]로 남긴 자리")])[1]/..', 6).catch(() => {});
      await cap('비어 있는 칸은 [확인 필요]로 남기고 따로 모아 보여 줍니다', '이 자리를 채우지 않으면 검수 단계에서 보류됩니다');
      await spot(null);
      await scrollTop();
      await click('#aiBtn', 700);
      await sleep(500);
      await scrollTo('#briefBox', 110);
      await spot('#briefBox', 6);
      await cap('「AI에게 넘기기」는 조건을 담은 원고 요청서를 만들어 줍니다', '복사해 AI 채팅창에 붙여넣으면 AI가 원고를 씁니다 — 도구가 AI를 직접 호출하지는 않습니다');
      await spot(null);

      // ===== 03 원고 확인·수정 =====
      await scrollTop();
      await click('#tabbtn-3', 700);
      await ov('step', '03', '원고 확인·수정');
      await sleep(400);
      await scrollTo('#fullDraft', 140);
      await spot('#fullDraft', 6);
      await cap('초안 전체를 한 칸에서 읽고 직접 고칩니다', 'AI에게 받은 원고가 있다면 이 칸에 붙여넣습니다');
      await spot(null);
      // 상투 표현을 일부러 넣어 검사 시연
      const BAD = '바쁘신 가운데 귀한 시간을 내어 주셔서 감사합니다.';
      await page.locator('#fullDraft').evaluate((t) => {
        const v = t.value; const i = v.indexOf('\n', v.indexOf('\n') + 1); // 둘째 줄 끝
        t.focus(); t.setSelectionRange(i, i); t.scrollTop = 0;
      });
      const r3 = await rect('#fullDraft');
      await ov('move', r3.x + 420, r3.y + 60, 600); await sleep(700); await ov('ripple');
      await capNoWait('예를 들어 상투 표현을 한 문장 넣어 보겠습니다', '「바쁘신 가운데」「귀한 시간을 내어」는 기준본 7장 금칙 표현입니다');
      await page.keyboard.press('Enter');
      await page.keyboard.type(BAD, { delay: 60 * SPEED });
      await page.locator('#fullDraft').dispatchEvent('input');
      await sleep(2600);
      await spot('#fdStat', 6); await sleep(1300); await spot(null);
      await click('#fdCheck', 600);

      // ===== 04 검사 도구 =====
      await sleep(500);
      if (!(await page.locator('#tab-4').isVisible())) await click('#tabbtn-4', 600);
      await ov('step', '04', '검사 도구');
      await scrollTop();
      await scrollTo('#src', 130);
      await spot('#src', 6);
      await cap('「이 원고 검사」를 누르면 원고가 검사 도구로 넘어옵니다', '다른 곳에서 쓴 원고도 이 칸에 붙여넣어 검사할 수 있습니다');
      await spot(null);
      const five = page.locator('#targetRadios').getByText('5분', { exact: true });
      await scrollTo('#targetRadios', 200);
      await moveTo('#targetRadios', 500);
      await five.click(); await ov('ripple'); await sleep(500);
      await scrollTo('#threeCols', 120);
      await spotRect(await unionRect(['#threeCols', '#verdict']), 8);
      await cap('목표 시간을 고르면 공백 제외 글자 수와 예상 발화시간으로 분량을 판정합니다', '판정값은 ① 충족 ② 보완 ③ 통과+확인 필요 ④ 미달 ⑤ 판정 생략 다섯 가지');
      await spot(null);
      await scrollTo('#bannedResult', 120);
      await spot('#bannedResult', 6);
      await cap('금칙·상투 표현 검사가 방금 넣은 표현 두 개를 찾아냅니다', '도입 예우·권한 밖 약속·최상급 등 기준본 7장 목록(G-01~G-15)으로 검사');
      await spot(null);
      await scrollTo('#sentenceResult', 160);
      await spot('#sentenceResult', 6);
      await cap('문장 길이도 함께 봅니다', '30~50자 권장, 60자를 넘는 문장은 나눌 후보로 표시합니다');
      await spot(null);

      // 고친 뒤 다시 검사
      await scrollTop();
      await click('#tabbtn-3', 700);
      await ov('step', '03', '원고 확인·수정');
      await scrollTo('#fullDraft', 140);
      await capNoWait('검사 결과를 보고 3단계로 돌아가 고칩니다');
      await page.locator('#fullDraft').evaluate((t, bad) => {
        const i = t.value.indexOf(bad); t.focus(); t.setSelectionRange(i - 1, i + bad.length); t.scrollTop = 0;
      }, BAD);
      await sleep(1600);
      await ov('ripple');
      await page.keyboard.press('Backspace');
      await page.locator('#fullDraft').dispatchEvent('input');
      await sleep(1200);
      await click('#fdCheck', 600);
      await sleep(400);
      if (!(await page.locator('#tab-4').isVisible())) await click('#tabbtn-4', 600);
      await ov('step', '04', '검사 도구');
      const five2 = page.locator('#targetRadios').getByText('5분', { exact: true });
      await five2.click().catch(() => {});
      await scrollTo('#bannedResult', 120);
      await spot('#bannedResult', 6);
      await cap('다시 검사하면 금칙 표현은 「해당 없음」으로 바뀝니다');
      await spot(null);

      // ===== 05 최종 원고 =====
      await scrollTop();
      await click('#tabbtn-5', 700);
      await ov('step', '05', '최종 원고');
      await sleep(400);
      await scrollTo('#finalPreview', 120);
      await spot('#finalPreview', 6);
      await cap('3단계에서 고친 원고가 그대로 넘어옵니다', '여기서는 고칠 수 없고, 마지막으로 눈으로 확인한 뒤 저장합니다');
      await spot(null);
      await scrollTo('#confirmList', 260);
      await spot('#confirmList', 8);
      await cap('발화 전에 채워야 할 [확인 필요] 자리를 모아 보여 줍니다');
      await spot(null);
      await scrollTo('#fdHwpx', 330);
      await spotRect(await unionRect(['#fdHwpx', '#finalCopy']), 8);
      await cap('원고 hwpx · docx · 큐카드 hwpx · txt로 저장할 수 있습니다', 'hwpx는 10-1 표준 보고양식을 복제해 글자만 채우고, 큐카드(10-2)는 요청할 때만 만듭니다');
      await spot(null);
      await click('#fdHwpx', 600);
      await sleep(900);
      await scrollTo('#histOut', 220);
      await spot('#histOut', 6);
      await cap('저장한 hwpx는 한글에서 열어 서식을 확인합니다', '저장할 때마다 작성이력이 한 줄 남습니다(본문 제외, 이 브라우저에만 기록)');
      await spot(null);
      await ov('caption', '');
      await ov('step', '');
      await ov('cursor', false);
      await sleep(900);
    });
  }

  if (want('rules')) await scene('rules', 15000);
  if (want('outro')) await scene('outro', 7000);
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });

// HANARO Judge — 언어 팩
// 사용법: URL에 ?lang=en 추가하면 영문 전환
// 예: http://192.168.1.117/operator_scoring.html?lang=en

const LANG = {

  ko: {
    // ── 공통 ──
    confirm_ok:        '확인',
    confirm_cancel:    '취소',
    server_connecting: '⏳ 서버 연결 중…',
    server_connected:  '✓ 서버 연결됨',
    error_prefix:      '오류: ',

    // ── Setup ──
    mode_training:     '📚 수련 (Training)',
    mode_competition:  '🏆 경기 (Competition)',
    mode_training_desc:'자유 품새 — 각 선수가 수련한 품새를 시연합니다.\n품새 이름은 경기 중 Display에서 편집할 수 있습니다.',
    mode_comp_desc:    '지정 품새 — 모든 선수가 동일한 품새를 시연합니다.\nSetup에서 라운드별 품새명을 미리 입력하세요.',
    access_open:       '🔓 개방',
    access_password:   '🔒 비밀번호',
    access_open_desc:  '같은 Wi-Fi의 누구나 심판으로 접속할 수 있습니다.',
    poomsae_per_round: '라운드당 품새',
    num_rounds:        '라운드 수',
    poomsae_designated:'지정 품새',
    poomsae_free:      '자유 품새',
    start_division:    '경기 시작 →',

    // ── Operator ──
    open_scoring:      '▶ 채점 시작',
    close_scoring:     '■ 채점 마감',
    finalize:          '✓ 확정',
    finalize_ceremony: '✓ 확정 & 시상',
    manage_scores:     '⚖ 점수 관리',
    forfeit:           '⚑ 기권',
    forfeit_confirm:   (name) => `기권 처리하시겠습니까?\n\n선수: ${name}\n\n점수 없이 마감하며, 순위에서 최하위로 배치됩니다.`,
    retract:           '↩ 재오픈',
    retract_confirm:   (name) => `${name}의 점수를 취소하고 재제출하게 할까요?`,
    retract_done:      (name) => `↩ ${name} 재오픈 — 심판 앱에서 점수를 다시 제출해 주세요`,
    eliminate_confirm: (names) => `탈락 처리하시겠습니까?\n\n${names}\n\n해당 선수들은 다음 라운드에서 제외됩니다.\n(기록은 그대로 보존됩니다.)`,
    eliminate_done:    (n) => `${n}명 탈락 처리 완료 — 다음 라운드로 진행합니다`,
    finish_confirm:    '현재 순위로 시상을 마무리합니까?\n\n다음 라운드 없이 지금 시상합니다.',
    ceremony_launched: '🏆 시상 화면이 Display에 표시됩니다!',
    next_round:        (n) => `→ ${n}라운드`,
    all_advance:       (n) => `→ ${n}라운드 전원 진출`,
    finish_here:       '🏆 현재 순위로 시상 마무리',
    eliminate_btn:     (n) => `${n}명 탈락 처리 후 다음 라운드`,
    round_done:        (cur, tot) => `${cur}라운드 완료${tot > 1 ? ` — ${cur+1}라운드 준비` : ''}`,
    pending_badge:     '미제출',
    no_scores_yet:     '아직 제출된 점수가 없습니다.',
    scoring_open_msg:  (n) => `채점 진행 중 — ${n}명 제출`,

    // ── Judge App ──
    draft_restored:    '초안 복원 — 이전에 입력한 점수가 복원되었습니다',
    reopen_alert:      '⚠ 운영자가 채점을 재오픈했습니다 — 점수를 다시 확인하고 제출하세요',
    submit_btn:        '제출',
    round_wait_title:  (cur) => `${cur}라운드 완료`,
    round_wait_sub:    (cur, tot) => `${cur}/${tot} 라운드 제출 완료.\n${cur+1}라운드를 기다려 주세요…`,
    deduct_03:         '감점 0.3점 (동작오류 · 기합누락 · 진행선 이탈)',
    deduct_01:         '감점 0.1점 (각도 · 높이 · 시선 미세오류)',
    correct_01:        '0.1점 정정',
    correct_03:        '0.3점 정정',

    // ── Display ──
    standby:           'STANDBY',
    standby_sub:       '경기 시작을 기다리는 중…',
    collecting:        (n, tot) => `채점 수집 중… ${n} / ${tot}명`,
    scoring_open:      '● 채점 진행 중',
    scoring_closed:    '● 채점 마감',
    live_rankings:     'LIVE RANKINGS',
    no_results:        '결과 없음',

    // ── Report ──
    forfeit_label:     '기권',
    rank_col:          '순위',
    performer_col:     '선수',
    average_col:       '평균',
    judges_col:        '심판 수',
  },

  en: {
    // ── Common ──
    confirm_ok:        'OK',
    confirm_cancel:    'Cancel',
    server_connecting: '⏳ Connecting to server…',
    server_connected:  '✓ Server connected',
    error_prefix:      'Error: ',

    // ── Setup ──
    mode_training:     '📚 Training',
    mode_competition:  '🏆 Competition',
    mode_training_desc:'Free Poomsae — each competitor performs their own poomsae.\nPoomsae name can be entered on the Display screen during the event.',
    mode_comp_desc:    'Designated Poomsae — all competitors perform the same poomsae.\nEnter poomsae names per round in Setup.',
    access_open:       '🔓 Open',
    access_password:   '🔒 Password',
    access_open_desc:  'Anyone on the same Wi-Fi can connect as a judge.',
    poomsae_per_round: 'Poomsae per Round',
    num_rounds:        'Number of Rounds',
    poomsae_designated:'Designated Poomsae',
    poomsae_free:      'Free Poomsae',
    start_division:    'Start Division →',

    // ── Operator ──
    open_scoring:      '▶ Open Scoring',
    close_scoring:     '■ Close Scoring',
    finalize:          '✓ Finalize',
    finalize_ceremony: '✓ Finalize & Award Ceremony',
    manage_scores:     '⚖ Manage Scores',
    forfeit:           '⚑ Forfeit',
    forfeit_confirm:   (name) => `Mark as forfeit?\n\nPerformer: ${name}\n\nNo score will be recorded. This performer will be ranked last.`,
    retract:           '↩ Re-open',
    retract_confirm:   (name) => `Cancel ${name}'s score and allow re-submission?`,
    retract_done:      (name) => `↩ ${name} re-opened — please re-submit from the judge app`,
    eliminate_confirm: (names) => `Eliminate from next round?\n\n${names}\n\nThese performers will not participate in the next round.\n(Results are preserved.)`,
    eliminate_done:    (n) => `${n} performer${n>1?'s':''} eliminated — advancing to next round`,
    finish_confirm:    'Finalize with current rankings?\n\nNo further rounds will be held.',
    ceremony_launched: '🏆 Award Ceremony launched on Display!',
    next_round:        (n) => `→ Round ${n}`,
    all_advance:       (n) => `→ All advance to Round ${n}`,
    finish_here:       '🏆 Award with Current Rankings',
    eliminate_btn:     (n) => `Eliminate ${n} & Advance`,
    round_done:        (cur, tot) => `Round ${cur} Complete${tot > 1 ? ` — Preparing Round ${cur+1}` : ''}`,
    pending_badge:     'Pending',
    no_scores_yet:     'No scores submitted yet.',
    scoring_open_msg:  (n) => `Scoring open — ${n} submitted`,

    // ── Judge App ──
    draft_restored:    'Draft restored — your previous scores have been recovered',
    reopen_alert:      '⚠ Operator has re-opened scoring — please review and re-submit your scores',
    submit_btn:        'Submit',
    round_wait_title:  (cur) => `Round ${cur} Complete`,
    round_wait_sub:    (cur, tot) => `Round ${cur}/${tot} submitted.\nStand by for Round ${cur+1}…`,
    deduct_03:         'Deduct 0.3 (Major error · Missing kihap · Out of line)',
    deduct_01:         'Deduct 0.1 (Angle · Height · Eye focus)',
    correct_01:        'Correct +0.1',
    correct_03:        'Correct +0.3',

    // ── Display ──
    standby:           'STANDBY',
    standby_sub:       'Waiting for division to begin…',
    collecting:        (n, tot) => `Collecting scores… ${n} / ${tot} judges`,
    scoring_open:      '● SCORING OPEN',
    scoring_closed:    '● SCORING CLOSED',
    live_rankings:     'LIVE RANKINGS',
    no_results:        'No results yet',

    // ── Report ──
    forfeit_label:     'Forfeit',
    rank_col:          'Rank',
    performer_col:     'Performer',
    average_col:       'Average',
    judges_col:        'Judges',
  }
};

// ── 언어 감지 및 t() 함수 ──
const _lang = (new URLSearchParams(location.search).get('lang')
  || localStorage.getItem('hj_lang')
  || 'ko');
const L = LANG[_lang] || LANG.ko;
function t(key, ...args){
  const val = L[key] ?? LANG.ko[key];
  if(typeof val === 'function') return val(...args);
  return val ?? key;
}
// 저장
try{ localStorage.setItem('hj_lang', _lang); }catch(e){}

// 비교분석 COMMENT(frontend/api/roadmap.py의 SYSTEM_PROMPT로 만든 글)를 화면용 줄 목록으로 나눈다.
// 2026-10-24부터 코멘트가 "[한 줄 요약]" 같은 대괄호 제목 줄 + "• " 문장 형식이라, 제목 줄은 소제목으로,
// 나머지는 문단으로 그린다. 예전 형식(제목 없는 한 덩어리 문단)이나 스트리밍 중 덜 써진 글도 그대로
// 문단으로 나와서 깨지지 않는다.
export function splitComment(text) {
  return (text ?? '')
    .split('\n')
    .map((line) => line.trim())
    .filter(Boolean)
    .map((line) => {
      const heading = line.match(/^\[(.+)\]$/)
      return heading ? { type: 'heading', text: heading[1].trim() } : { type: 'text', text: line }
    })
}

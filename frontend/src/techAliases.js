// 사용자가 한글로 입력하는 기술명을 공고 쪽(주로 영문으로 크롤링됨) techstack 행과 같은
// 걸로 묶어주기 위한 별칭표. SpecPool.jsx/Resume.jsx의 getOrCreateId(Ids)가 techstack에
// 새로 넣기 전에 먼저 이 표로 정규화한다 — "자바"로 입력해도 실제로는 "Java" 행을 찾거나
// 만든다. 완전한 사전이 목표가 아니라 흔한 것 위주로만 채워두고 필요할 때마다 추가한다.
export const TECH_ALIASES = {
  자바: 'Java',
  자바스크립트: 'JavaScript',
  타입스크립트: 'TypeScript',
  파이썬: 'Python',
  C언어: 'C',
  씨언어: 'C',
  씨쁠쁠: 'C++',
  씨플플: 'C++',
  씨샵: 'C#',
  코틀린: 'Kotlin',
  스위프트: 'Swift',
  루비: 'Ruby',
  리눅스: 'Linux',
  유닉스: 'Unix',
  도커: 'Docker',
  쿠버네티스: 'Kubernetes',
  깃: 'Git',
  깃허브: 'GitHub',
  깃랩: 'GitLab',
  젠킨스: 'Jenkins',
  스프링: 'Spring',
  스프링부트: 'Spring Boot',
  리액트: 'React',
  장고: 'Django',
  플라스크: 'Flask',
  노드: 'Node.js',
  노드제이에스: 'Node.js',
  몽고디비: 'MongoDB',
  레디스: 'Redis',
  오라클: 'Oracle',
  셀레니움: 'Selenium',
  // 표기만 다른 영문 중복 — 2026-10-24 DB 정리에서 하나로 합친 이름으로 맞춘다(다시 따로 생기지 않게)
  NodeJS: 'Node.js',
  VueJS: 'Vue.js',
  'HTML 5': 'HTML5',
  'Power Point': 'PowerPoint',
  'Microsoft word': 'Microsoft Word',
  'Solid Works': 'Solidworks',
  분석능력: '분석 능력',
  '생명 공학': '생명공학',
}

export function normalizeTechName(name) {
  const trimmed = name.trim()
  return TECH_ALIASES[trimmed] ?? trimmed
}

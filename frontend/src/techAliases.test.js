// techAliases.js 단위테스트 — 한글로 입력한 기술명을 공고 쪽 영문 기술명과 맞추는 규칙.
// "자바"로 등록하면 비교분석이 공고의 "Java"를 못 알아보던 버그(2026-10)의 회귀 테스트.
// 실행: frontend 폴더에서 `npm test`
import { describe, expect, it } from 'vitest'
import { TECH_ALIASES, normalizeTechName } from './techAliases'

describe('normalizeTechName', () => {
  it('한글 기술명을 영문으로 바꾼다', () => {
    expect(normalizeTechName('자바')).toBe('Java')
    expect(normalizeTechName('파이썬')).toBe('Python')
    expect(normalizeTechName('스프링부트')).toBe('Spring Boot')
    expect(normalizeTechName('노드')).toBe('Node.js')
  })

  it('C 계열은 서로 다른 기술로 구분한다', () => {
    expect(normalizeTechName('C언어')).toBe('C')
    expect(normalizeTechName('씨쁠쁠')).toBe('C++')
    expect(normalizeTechName('씨샵')).toBe('C#')
  })

  it('앞뒤 공백을 지운다', () => {
    expect(normalizeTechName('  자바  ')).toBe('Java')
    expect(normalizeTechName('  Docker ')).toBe('Docker')
  })

  it('별칭표에 없는 이름은 그대로 둔다', () => {
    expect(normalizeTechName('Java')).toBe('Java')
    expect(normalizeTechName('Figma')).toBe('Figma')
  })

  it('이미 정규화된 이름을 다시 넣어도 결과가 같다', () => {
    for (const name of Object.keys(TECH_ALIASES)) {
      const once = normalizeTechName(name)
      expect(normalizeTechName(once)).toBe(once)
    }
  })
})

describe('TECH_ALIASES', () => {
  it('별칭의 결과는 모두 비어 있지 않은 영문/기호 이름이다', () => {
    for (const [alias, target] of Object.entries(TECH_ALIASES)) {
      expect(target.trim(), alias).not.toBe('')
      expect(target, alias).not.toMatch(/[가-힣]/)
    }
  })
})

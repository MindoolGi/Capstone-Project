// commentSections.js 단위테스트 — 비교분석 코멘트를 소제목/문단으로 나누기.
import { describe, expect, it } from 'vitest'
import { splitComment } from './commentSections'

describe('splitComment', () => {
  it('대괄호 줄은 소제목, 나머지는 문단', () => {
    const text = '[한 줄 요약]\n• Java는 갖췄어요.\n\n[추천 자격증]\n• 정보처리기사'
    expect(splitComment(text)).toEqual([
      { type: 'heading', text: '한 줄 요약' },
      { type: 'text', text: '• Java는 갖췄어요.' },
      { type: 'heading', text: '추천 자격증' },
      { type: 'text', text: '• 정보처리기사' },
    ])
  })

  it('예전 형식(제목 없는 한 문단)도 그대로 문단 하나', () => {
    expect(splitComment('뮤즈라이브 백엔드 엔지니어에 도전하시는군요.')).toEqual([
      { type: 'text', text: '뮤즈라이브 백엔드 엔지니어에 도전하시는군요.' },
    ])
  })

  it('문장 안의 대괄호는 소제목이 아님', () => {
    expect(splitComment('• [보유 기술]을 이력서에 넣으세요')[0].type).toBe('text')
  })

  it('스트리밍 중 덜 써진 제목 줄은 아직 문단', () => {
    expect(splitComment('[한 줄 요')).toEqual([{ type: 'text', text: '[한 줄 요' }])
  })

  it('빈 값', () => {
    expect(splitComment('')).toEqual([])
    expect(splitComment(null)).toEqual([])
  })
})

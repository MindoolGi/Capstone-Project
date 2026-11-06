package com.futuredrive.backend.roadmap;

import com.futuredrive.backend.supabase.SupabaseRestClient;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * CLAUDE.md 4번 항목 "Roadmap API" 중 생성(POST /roadmap)을 뺀 나머지. 생성은 Gemini가
 * 자연어 설명을 붙여주는 부분이 필요해서(CLAUDE.md 6번) Chat API와 같은 이유로 보류 —
 * 나머지(목록/상세/완료 처리/삭제)는 순수 DB 조작이라 바로 만들 수 있다.
 *
 * CLAUDE.md 6번 항목: 로드맵/To-Do 완료율 같은 "실제 집계값"은 예측이 아니라 사실이라
 * 화면에 보여줘도 된다는 원칙이 있다(이전에 있던 고정값 75% 도넛차트는 그래서 제거됐었음).
 * {@link #jobs}가 돌려주는 completed/total이 그 실제 집계값이다.
 */
@RestController
@RequestMapping("/roadmap")
public class RoadmapController {

  private final SupabaseRestClient supabase;

  public RoadmapController(SupabaseRestClient supabase) {
    this.supabase = supabase;
  }

  /** 로드맵을 만들어둔 공고(목표 기업/직무) 목록 — 공고별 완료 개수/전체 개수 포함, 최근에 만든 공고 먼저. */
  @GetMapping("/jobs")
  @SuppressWarnings("unchecked")
  public List<Map<String, Object>> jobs(@AuthenticationPrincipal Jwt jwt) {
    List<Map<String, Object>> rows = supabase.get(
        "/roadmap?select=job_id,is_completed,job(title,company(name))&user_id=eq." + jwt.getSubject()
            + "&order=id.desc",
        jwt.getTokenValue(), new ParameterizedTypeReference<>() {});

    Map<Object, Map<String, Object>> byJob = new LinkedHashMap<>();
    for (Map<String, Object> row : rows) {
      Object jobId = row.get("job_id");
      Map<String, Object> entry = byJob.computeIfAbsent(jobId, id -> {
        Map<String, Object> job = (Map<String, Object>) row.get("job");
        Map<String, Object> company = job != null ? (Map<String, Object>) job.get("company") : null;
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("jobId", id);
        m.put("title", job != null ? job.get("title") : null);
        m.put("companyName", company != null ? company.get("name") : null);
        m.put("total", 0);
        m.put("completed", 0);
        return m;
      });
      entry.put("total", (int) entry.get("total") + 1);
      if (Boolean.TRUE.equals(row.get("is_completed"))) {
        entry.put("completed", (int) entry.get("completed") + 1);
      }
    }
    return List.copyOf(byJob.values());
  }

  /** 특정 공고 하나의 로드맵 스텝 전체(순서대로). */
  @GetMapping("/{jobId}")
  public List<Map<String, Object>> steps(@AuthenticationPrincipal Jwt jwt, @PathVariable long jobId) {
    return supabase.get(
        "/roadmap?select=id,step_order,is_completed,techstack(name)"
            + "&user_id=eq." + jwt.getSubject() + "&job_id=eq." + jobId
            + "&order=step_order.asc.nullslast",
        jwt.getTokenValue(), new ParameterizedTypeReference<>() {});
  }

  @PatchMapping("/{id}/complete")
  public Map<String, Object> complete(
      @AuthenticationPrincipal Jwt jwt, @PathVariable long id, @RequestBody CompleteRequest request) {
    List<Map<String, Object>> rows = supabase.patch(
        "/roadmap?id=eq." + id + "&user_id=eq." + jwt.getSubject(),
        jwt.getTokenValue(), Map.of("is_completed", request.completed()),
        new ParameterizedTypeReference<>() {});
    return rows.isEmpty() ? Map.of() : rows.get(0);
  }

  /** 특정 공고에 대한 로드맵 전체 삭제(처음부터 다시 만들고 싶을 때). */
  @DeleteMapping("/{jobId}")
  public void deleteForJob(@AuthenticationPrincipal Jwt jwt, @PathVariable long jobId) {
    // 추천학습 할 일도 같이(캘린더 학습 일정은 cascade로 따라 지워짐) — core.py와 같은 동작 유지
    supabase.delete(
        "/learning_todo?job_id=eq." + jobId + "&user_id=eq." + jwt.getSubject(), jwt.getTokenValue());
    // 비교분석에서 세운 기술별 공부 계획(29번)도 — 29번이 없는 DB에선 실패하지만 지울 것도 없어서 넘긴다(core.py와 같음)
    try {
      supabase.delete(
          "/study_plan?job_id=eq." + jobId + "&user_id=eq." + jwt.getSubject(), jwt.getTokenValue());
    } catch (RuntimeException ignored) {
      // 29번 미적용
    }
    supabase.delete(
        "/roadmap?job_id=eq." + jobId + "&user_id=eq." + jwt.getSubject(), jwt.getTokenValue());
    supabase.delete(
        "/roadmap_summary?job_id=eq." + jobId + "&user_id=eq." + jwt.getSubject(), jwt.getTokenValue());
  }

  public record CompleteRequest(boolean completed) {}
}

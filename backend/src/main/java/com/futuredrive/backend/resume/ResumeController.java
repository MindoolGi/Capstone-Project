package com.futuredrive.backend.resume;

import com.futuredrive.backend.supabase.SupabaseRestClient;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * CLAUDE.md 4번 항목 "Resume API" 중 조회(GET)만 구현한다. 저장(PUT)은 Resume.jsx에 이미
 * 구현된 로직(마스터 풀 upsert + 3개 중간테이블 연결 + dedup)이 꽤 복잡하고, 지금 프론트는
 * Spring Boot를 거치지 않고 Supabase를 직접 호출해서 당장 옮겨도 실제로 써주는 호출자가
 * 없다 — 그래서 조회부터 먼저 만들고 저장은 보류한다.
 *
 * Resume.jsx와 동일한 "마스터 풀 + 부분집합" 조회 로직을 그대로 따른다(CLAUDE.md 6번 항목):
 * project/usertech/usercertificate는 유저 전체 마스터 풀이고, 이 이력서가 어떤 항목을
 * 포함하는지는 resume_project/resume_usertech/resume_usercertificate 중간테이블이 정한다.
 * personal/education/career만 resume.parsed_data 스냅샷에서 그대로 읽는다.
 */
@RestController
@RequestMapping("/resume")
public class ResumeController {

  private final SupabaseRestClient supabase;

  public ResumeController(SupabaseRestClient supabase) {
    this.supabase = supabase;
  }

  @GetMapping
  public List<Map<String, Object>> list(@AuthenticationPrincipal Jwt jwt) {
    return supabase.get(
        "/resume?select=id,title&user_id=eq." + jwt.getSubject() + "&order=id.asc",
        jwt.getTokenValue(), new ParameterizedTypeReference<>() {});
  }

  @GetMapping("/{resumeId}")
  @SuppressWarnings("unchecked")
  public Map<String, Object> detail(@AuthenticationPrincipal Jwt jwt, @PathVariable long resumeId) {
    String uid = jwt.getSubject();
    String token = jwt.getTokenValue();

    List<Map<String, Object>> resumeRows = supabase.get(
        "/resume?select=title,parsed_data&id=eq." + resumeId,
        token, new ParameterizedTypeReference<>() {});
    if (resumeRows.isEmpty()) return Map.of();
    Map<String, Object> resumeRow = resumeRows.get(0);

    List<Map<String, Object>> projectLinks = supabase.get(
        "/resume_project?select=project(title,description,start_date,end_date)&resume_id=eq." + resumeId,
        token, new ParameterizedTypeReference<>() {});
    List<Map<String, Object>> project = projectLinks.stream()
        .map(row -> toEntry((Map<String, Object>) row.get("project"), "start_date", "end_date", "title", "description"))
        .toList();

    List<Map<String, Object>> certLinks = supabase.get(
        "/resume_usercertificate?select=certificate_id,certificate(name)&resume_id=eq." + resumeId,
        token, new ParameterizedTypeReference<>() {});
    List<Object> certIds = certLinks.stream().map(row -> row.get("certificate_id")).toList();
    Map<Object, Map<String, Object>> certDetailById = certIds.isEmpty()
        ? Map.of()
        : supabase.get(
                "/usercertificate?select=certificate_id,acquired_date,issuer,grade&user_id=eq." + uid
                    + "&certificate_id=in.(" + joinIds(certIds) + ")",
                token, new ParameterizedTypeReference<List<Map<String, Object>>>() {})
            .stream()
            .collect(Collectors.toMap(row -> row.get("certificate_id"), row -> row));
    List<Map<String, Object>> license = certLinks.stream()
        .map(row -> {
          Map<String, Object> detail = certDetailById.getOrDefault(row.get("certificate_id"), Map.of());
          Map<String, Object> certificate = (Map<String, Object>) row.get("certificate");
          String name = certificate != null ? (String) certificate.get("name") : null;
          return entry(detail.get("acquired_date"), detail.get("issuer"), name, detail.get("grade"));
        })
        .toList();

    List<Map<String, Object>> techLinks = supabase.get(
        "/resume_usertech?select=techstack_id,techstack(name)&resume_id=eq." + resumeId,
        token, new ParameterizedTypeReference<>() {});
    List<Object> techIds = techLinks.stream().map(row -> row.get("techstack_id")).toList();
    Map<Object, Map<String, Object>> techDetailById = techIds.isEmpty()
        ? Map.of()
        : supabase.get(
                "/usertech?select=techstack_id,level&user_id=eq." + uid
                    + "&techstack_id=in.(" + joinIds(techIds) + ")",
                token, new ParameterizedTypeReference<List<Map<String, Object>>>() {})
            .stream()
            .collect(Collectors.toMap(row -> row.get("techstack_id"), row -> row));
    // skills는 simple 섹션이라 기술명이 period 자리, "수준/설명"이 title 자리에 들어간다
    // (Resume.jsx toSkillEntry와 동일한 관례 — frontend_resume_dropdown 버그의 원인이기도 했음).
    List<Map<String, Object>> skills = techLinks.stream()
        .map(row -> {
          Map<String, Object> detail = techDetailById.getOrDefault(row.get("techstack_id"), Map.of());
          Map<String, Object> techstack = (Map<String, Object>) row.get("techstack");
          String name = techstack != null ? (String) techstack.get("name") : null;
          return entry(name, "", detail.get("level"), "");
        })
        .toList();

    Object parsedData = resumeRow.get("parsed_data");
    Map<String, Object> pd = parsedData instanceof Map<?, ?> m ? (Map<String, Object>) m : Map.of();

    Map<String, Object> result = new LinkedHashMap<>();
    result.put("title", resumeRow.get("title"));
    result.put("personal", pd.getOrDefault("personal", Map.of()));
    result.put("education", pd.getOrDefault("education", List.of()));
    result.put("career", pd.getOrDefault("career", List.of()));
    result.put("project", project);
    result.put("license", license);
    result.put("skills", skills);
    return result;
  }

  private static Map<String, Object> toEntry(
      Map<String, Object> row, String periodKey, String periodSubKey, String titleKey, String noteKey) {
    if (row == null) row = Map.of();
    return entry(row.get(periodKey), row.get(periodSubKey), row.get(titleKey), row.get(noteKey));
  }

  private static Map<String, Object> entry(Object period, Object periodSub, Object title, Object note) {
    Map<String, Object> out = new LinkedHashMap<>();
    out.put("period", period != null ? period : "");
    out.put("periodSub", periodSub != null ? periodSub : "");
    out.put("title", title != null ? title : "");
    out.put("note", note != null ? note : "");
    return out;
  }

  private static String joinIds(List<Object> ids) {
    return ids.stream().map(String::valueOf).collect(Collectors.joining(","));
  }
}

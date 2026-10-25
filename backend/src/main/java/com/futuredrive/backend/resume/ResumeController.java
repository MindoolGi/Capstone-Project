package com.futuredrive.backend.resume;

import com.futuredrive.backend.supabase.SupabaseRestClient;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.function.Function;
import java.util.stream.Collectors;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.http.HttpStatus;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

/**
 * CLAUDE.md 4번 항목 "Resume API". Resume.jsx와 동일한 "마스터 풀 + 부분집합" 구조를
 * 그대로 따른다(CLAUDE.md 6번 항목): project/usertech/usercertificate는 유저 전체 마스터
 * 풀이고, 이 이력서가 어떤 항목을 포함하는지는 resume_project/resume_usertech/
 * resume_usercertificate 중간테이블이 정한다. personal/education/career만
 * resume.parsed_data 스냅샷에 저장한다.
 *
 * 저장(PUT)은 Resume.jsx의 handleSave를 그대로 포팅한 것 — 지금 프론트는 Spring Boot를
 * 거치지 않고 Supabase를 직접 호출해서 당장은 이 엔드포인트를 호출하는 곳이 없지만,
 * CLAUDE.md 4번 항목의 API 명세를 채우기 위해 먼저 만들어둔다.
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
        "/resume?select=id,title,is_default&user_id=eq." + jwt.getSubject() + "&order=id.asc",
        jwt.getTokenValue(), new ParameterizedTypeReference<>() {});
  }

  @GetMapping("/{resumeId}")
  public Map<String, Object> detail(@AuthenticationPrincipal Jwt jwt, @PathVariable long resumeId) {
    return buildDetail(jwt.getSubject(), jwt.getTokenValue(), resumeId);
  }

  @PutMapping("/{resumeId}")
  @SuppressWarnings("unchecked")
  public Map<String, Object> save(
      @AuthenticationPrincipal Jwt jwt, @PathVariable long resumeId, @RequestBody SaveRequest request) {
    String uid = jwt.getSubject();
    String token = jwt.getTokenValue();
    // 내 이력서인지 먼저 확인(사용자 토큰이라 RLS로 남의 이력서는 안 보임) — core.py와 같은 보호(2026-10-25 통합테스트에서 발견)
    List<Map<String, Object>> owned = supabase.get(
        "/resume?select=id&id=eq." + resumeId, token, new ParameterizedTypeReference<>() {});
    if (owned.isEmpty()) {
      throw new ResponseStatusException(HttpStatus.NOT_FOUND, "이력서를 찾을 수 없어요.");
    }

    // 기본정보(이름/생년월일/연락처/주소 등)는 이 이력서만의 값이라 user 테이블(계정 공용)은
    // 건드리지 않고, 이 이력서의 parsed_data 스냅샷에만 저장한다. project/license/skills는
    // 마스터 풀 테이블이 진짜 소스라 여기 안 넣는다(중복 저장 방지).
    Map<String, Object> parsedData = new LinkedHashMap<>();
    parsedData.put("personal", request.personal());
    parsedData.put("education", request.education());
    parsedData.put("career", request.career());
    supabase.patch("/resume?id=eq." + resumeId, token, Map.of("parsed_data", parsedData),
        new ParameterizedTypeReference<List<Map<String, Object>>>() {});

    // "가져오기"로 같은 항목을 두 번 담거나 같은 이름을 두 번 입력하면, 아래 upsert가 같은
    // 충돌 키를 가진 행을 한 번에 두 개 건드리게 돼서 Postgres가 통째로 에러를 낸다
    // ("ON CONFLICT DO UPDATE command cannot affect row a second time") — 그래서 저장 전에
    // 키 기준으로 먼저 하나만 남긴다(Resume.jsx dedupeByKey와 동일).
    List<Entry> projectEntries = dedupe(request.project(), e -> trimOrNull(e.title()));
    List<Entry> licenseEntries = dedupe(request.license(), e -> trimOrNull(e.title()));
    List<Entry> skillEntries = dedupe(request.skills(), e -> trimOrNull(e.period()));

    saveProjects(uid, token, resumeId, projectEntries);
    saveLicenses(uid, token, resumeId, licenseEntries);
    saveSkills(uid, token, resumeId, skillEntries);

    return buildDetail(uid, token, resumeId);
  }

  // project 테이블 자체가 "마스터 풀"이다. (user_id, title) 기준으로 upsert(본인 소유 행이라
  // DO UPDATE 써도 RLS 문제 없음). 이 이력서에 포함시킬 항목(resume_project)만 교체하고,
  // project 자체는 지우지 않는다 — 다른 이력서가 같은 프로젝트를 쓰고 있을 수 있어서.
  private void saveProjects(String uid, String token, long resumeId, List<Entry> entries) {
    List<Map<String, Object>> rows = entries.stream()
        .map(e -> {
          Map<String, Object> m = new LinkedHashMap<>();
          m.put("user_id", uid);
          m.put("title", e.title().trim());
          m.put("description", e.note());
          m.put("start_date", e.period());
          m.put("end_date", e.periodSub());
          return m;
        })
        .toList();

    Map<String, Long> projectIdByTitle = new LinkedHashMap<>();
    if (!rows.isEmpty()) {
      List<Map<String, Object>> upserted = supabase.upsert(
          "/project?on_conflict=user_id,title&select=id,title", token, rows,
          new ParameterizedTypeReference<>() {});
      for (Map<String, Object> row : upserted) {
        projectIdByTitle.put((String) row.get("title"), asLong(row.get("id")));
      }
    }

    supabase.delete("/resume_project?resume_id=eq." + resumeId, token);

    if (!projectIdByTitle.isEmpty()) {
      List<Map<String, Object>> links = projectIdByTitle.values().stream()
          .map(projectId -> Map.<String, Object>of(
              "resume_id", resumeId, "project_id", projectId, "user_id", uid))
          .toList();
      supabase.insert("/resume_project", token, links);
    }
  }

  // certificate(공유 어휘)는 get-or-create. usercertificate(마스터 풀)에는 취득일/발급기관/
  // 등급까지 같이 upsert(본인 소유 행이라 DO UPDATE 가능). 이 이력서에 포함시킬 항목
  // (resume_usercertificate)만 별도로 교체.
  private void saveLicenses(String uid, String token, long resumeId, List<Entry> entries) {
    Map<String, Long> certIds = getOrCreateIds("certificate", entries.stream().map(Entry::title).toList(), token);

    List<Map<String, Object>> detailRows = entries.stream()
        .filter(e -> certIds.containsKey(e.title().trim()))
        .map(e -> {
          Map<String, Object> m = new LinkedHashMap<>();
          m.put("user_id", uid);
          m.put("certificate_id", certIds.get(e.title().trim()));
          m.put("acquired_date", blankToNull(e.period()));
          m.put("issuer", blankToNull(e.periodSub()));
          m.put("grade", blankToNull(e.note()));
          return m;
        })
        .toList();
    if (!detailRows.isEmpty()) {
      supabase.upsert("/usercertificate?on_conflict=user_id,certificate_id", token, detailRows,
          new ParameterizedTypeReference<List<Map<String, Object>>>() {});
    }

    supabase.delete("/resume_usercertificate?resume_id=eq." + resumeId, token);

    List<Map<String, Object>> links = entries.stream()
        .filter(e -> certIds.containsKey(e.title().trim()))
        .map(e -> Map.<String, Object>of(
            "resume_id", resumeId, "certificate_id", certIds.get(e.title().trim()), "user_id", uid))
        .toList();
    if (!links.isEmpty()) {
      supabase.insert("/resume_usercertificate", token, links);
    }
  }

  // techstack(공유 어휘) get-or-create, usertech(마스터 풀)에 수준/설명까지 upsert. skills는
  // simple 섹션이라 기술명이 title이 아니라 period 자리에 들어간다(Resume.jsx와 동일 관례).
  private void saveSkills(String uid, String token, long resumeId, List<Entry> entries) {
    Map<String, Long> techIds = getOrCreateIds("techstack", entries.stream().map(Entry::period).toList(), token);

    List<Map<String, Object>> detailRows = entries.stream()
        .filter(e -> techIds.containsKey(e.period().trim()))
        .map(e -> {
          Map<String, Object> m = new LinkedHashMap<>();
          m.put("user_id", uid);
          m.put("techstack_id", techIds.get(e.period().trim()));
          m.put("level", blankToNull(e.title()));
          return m;
        })
        .toList();
    if (!detailRows.isEmpty()) {
      supabase.upsert("/usertech?on_conflict=user_id,techstack_id", token, detailRows,
          new ParameterizedTypeReference<List<Map<String, Object>>>() {});
    }

    supabase.delete("/resume_usertech?resume_id=eq." + resumeId, token);

    List<Map<String, Object>> links = entries.stream()
        .filter(e -> techIds.containsKey(e.period().trim()))
        .map(e -> Map.<String, Object>of(
            "resume_id", resumeId, "techstack_id", techIds.get(e.period().trim()), "user_id", uid))
        .toList();
    if (!links.isEmpty()) {
      supabase.insert("/resume_usertech", token, links);
    }
  }

  /** 공유 어휘 테이블(techstack/certificate)은 update 권한이 없어 upsert 금지 — 있으면 재사용, 없으면 insert만. */
  private Map<String, Long> getOrCreateIds(String table, List<String> rawNames, String token) {
    List<String> names = rawNames.stream()
        .filter(Objects::nonNull)
        .map(String::trim)
        .filter(s -> !s.isEmpty())
        .distinct()
        .toList();
    if (names.isEmpty()) return Map.of();

    String inList = names.stream().map(ResumeController::quoteForIn).collect(Collectors.joining(","));
    List<Map<String, Object>> existing = supabase.get(
        "/" + table + "?select=id,name&name=in.(" + inList + ")",
        token, new ParameterizedTypeReference<>() {});

    Map<String, Long> idByName = new LinkedHashMap<>();
    for (Map<String, Object> row : existing) {
      idByName.put((String) row.get("name"), asLong(row.get("id")));
    }

    List<String> missing = names.stream().filter(n -> !idByName.containsKey(n)).toList();
    if (!missing.isEmpty()) {
      List<Map<String, Object>> insertBody = missing.stream()
          .map(n -> Map.<String, Object>of("name", n))
          .toList();
      List<Map<String, Object>> inserted = supabase.insertReturning(
          "/" + table + "?select=id,name", token, insertBody, new ParameterizedTypeReference<>() {});
      for (Map<String, Object> row : inserted) {
        idByName.put((String) row.get("name"), asLong(row.get("id")));
      }
    }
    return idByName;
  }

  @SuppressWarnings("unchecked")
  private Map<String, Object> buildDetail(String uid, String token, long resumeId) {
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

  private static List<Entry> dedupe(List<Entry> items, Function<Entry, String> keyFn) {
    if (items == null) return List.of();
    Set<String> seen = new HashSet<>();
    List<Entry> out = new ArrayList<>();
    for (Entry e : items) {
      String key = keyFn.apply(e);
      if (key == null || key.isEmpty() || !seen.add(key)) continue;
      out.add(e);
    }
    return out;
  }

  private static String trimOrNull(String s) {
    return s == null ? null : s.trim();
  }

  private static String blankToNull(String s) {
    return s == null || s.isBlank() ? null : s;
  }

  private static long asLong(Object value) {
    return ((Number) value).longValue();
  }

  /** PostgREST in.() 필터는 값에 쉼표/괄호가 섞이면 깨질 수 있어 각 값을 큰따옴표로 감싼다. */
  private static String quoteForIn(String value) {
    String escaped = value.replace("\"", "\\\"");
    return URLEncoder.encode("\"" + escaped + "\"", StandardCharsets.UTF_8).replace("+", "%20");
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

  public record Entry(String period, String periodSub, String title, String note) {
    public Entry {
      period = period == null ? "" : period;
      periodSub = periodSub == null ? "" : periodSub;
      title = title == null ? "" : title;
      note = note == null ? "" : note;
    }
  }

  public record SaveRequest(
      Map<String, Object> personal,
      List<Object> education,
      List<Object> career,
      List<Entry> project,
      List<Entry> license,
      List<Entry> skills) {
    public SaveRequest {
      project = project == null ? List.of() : project;
      license = license == null ? List.of() : license;
      skills = skills == null ? List.of() : skills;
    }
  }
}

package com.futuredrive.backend.user;

import com.futuredrive.backend.supabase.SupabaseRestClient;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RestController;

/**
 * CLAUDE.md 4번 항목 "User API" 그룹 중 Spring Boot가 실제로 맡을 부분만 구현한다.
 * {@code PATCH /user/email}, {@code PATCH /user/password}는 만들지 않는다 — 이메일은
 * 표시만 하고 변경 불가로 결정됐고(CLAUDE.md 8번), 비밀번호는 Supabase Auth가 프론트엔드에서
 * 직접 처리한다(CLAUDE.md 5번) — 둘 다 Spring Boot가 관여할 일이 없다.
 */
@RestController
public class UserController {

  private final SupabaseRestClient supabase;

  public UserController(SupabaseRestClient supabase) {
    this.supabase = supabase;
  }

  @GetMapping("/user/me")
  public Map<String, Object> me(@AuthenticationPrincipal Jwt jwt) {
    List<Map<String, Object>> rows = supabase.get(
        "/user?id=eq." + jwt.getSubject() + "&select=*",
        jwt.getTokenValue(),
        new ParameterizedTypeReference<>() {});
    return rows.isEmpty() ? Map.of() : rows.get(0);
  }

  /**
   * 대시보드 사이드바(내 스펙/내 자격증/내 프로젝트/내 커리어)가 쓰는 요약 정보.
   * 프론트엔드가 지금 Dashboard.jsx에서 직접 4번 병렬 조회하는 것과 동일한 로직을
   * 서버에서 한 번에 모아서 돌려준다 — 기준 이력서(career)는 is_default가 있으면 그것,
   * 없으면 가장 먼저 만든 이력서를 쓴다(Dashboard.jsx와 동일한 정렬 기준).
   */
  @GetMapping("/user/summary")
  @SuppressWarnings("unchecked")
  public Map<String, Object> summary(@AuthenticationPrincipal Jwt jwt) {
    String uid = jwt.getSubject();
    String token = jwt.getTokenValue();

    List<Map<String, Object>> techRows = supabase.get(
        "/usertech?select=techstack(name)&user_id=eq." + uid,
        token, new ParameterizedTypeReference<>() {});
    List<String> skills = techRows.stream()
        .map(row -> (Map<String, Object>) row.get("techstack"))
        .filter(Objects::nonNull)
        .map(ts -> (String) ts.get("name"))
        .filter(Objects::nonNull)
        .toList();

    List<Map<String, Object>> projects = supabase.get(
        "/project?select=title,description,start_date,end_date&user_id=eq." + uid + "&order=id",
        token, new ParameterizedTypeReference<>() {});

    List<Map<String, Object>> certRows = supabase.get(
        "/usercertificate?select=grade,certificate(name)&user_id=eq." + uid,
        token, new ParameterizedTypeReference<>() {});
    List<Map<String, Object>> certs = certRows.stream()
        .map(row -> {
          Map<String, Object> certificate = (Map<String, Object>) row.get("certificate");
          String name = certificate != null ? (String) certificate.get("name") : null;
          if (name == null) return null;
          Map<String, Object> out = new LinkedHashMap<>();
          out.put("name", name);
          out.put("grade", row.get("grade"));
          return out;
        })
        .filter(Objects::nonNull)
        .toList();

    List<Map<String, Object>> resumeRows = supabase.get(
        "/resume?select=parsed_data&user_id=eq." + uid
            + "&order=is_default.desc,id.asc&limit=1",
        token, new ParameterizedTypeReference<>() {});
    List<Object> career = List.of();
    if (!resumeRows.isEmpty()) {
      Object parsedData = resumeRows.get(0).get("parsed_data");
      if (parsedData instanceof Map<?, ?> pd && pd.get("career") instanceof List<?> list) {
        career = (List<Object>) list;
      }
    }

    Map<String, Object> result = new LinkedHashMap<>();
    result.put("skills", skills);
    result.put("projects", projects);
    result.put("certs", certs);
    result.put("career", career);
    return result;
  }

  @PatchMapping("/user/name")
  public Map<String, Object> updateName(
      @AuthenticationPrincipal Jwt jwt, @Valid @RequestBody NameUpdateRequest request) {
    List<Map<String, Object>> rows = supabase.patch(
        "/user?id=eq." + jwt.getSubject(),
        jwt.getTokenValue(),
        Map.of("name", request.name()),
        new ParameterizedTypeReference<>() {});
    return rows.isEmpty() ? Map.of() : rows.get(0);
  }

  public record NameUpdateRequest(@NotBlank String name) {}

  /**
   * MyPage.jsx와 동일한 경로 관례: 확장자 없이 {@code <uid>/avatar} 고정 경로로 항상
   * 덮어쓴다(파일이 계속 안 쌓이게). 공개 버킷이라 URL은 서명 없이 바로 접근 가능 — 경로가
   * 그대로라 브라우저가 옛날 이미지를 캐시할 수 있어서 쿼리스트링으로 캐시를 무효화한다.
   */
  @PutMapping("/user/profile-image")
  public Map<String, Object> uploadProfileImage(
      @AuthenticationPrincipal Jwt jwt,
      @RequestHeader("Content-Type") String contentType,
      @RequestBody byte[] file) {
    String uid = jwt.getSubject();
    String token = jwt.getTokenValue();
    String path = uid + "/avatar";

    supabase.uploadToStorage("avatars", path, contentType, file, token);

    String publicUrl = supabase.publicStorageUrl("avatars", path) + "?v=" + System.currentTimeMillis();
    List<Map<String, Object>> rows = supabase.patch(
        "/user?id=eq." + uid, token, Map.of("avatar_url", publicUrl),
        new ParameterizedTypeReference<>() {});
    return rows.isEmpty() ? Map.of() : rows.get(0);
  }
}

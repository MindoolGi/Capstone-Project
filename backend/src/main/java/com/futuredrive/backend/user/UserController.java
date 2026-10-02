package com.futuredrive.backend.user;

import com.futuredrive.backend.supabase.SupabaseRestClient;
import java.util.List;
import java.util.Map;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * CLAUDE.md 4번 항목 "User API" 그룹. 지금은 GET /user/me 하나만 — JWT 검증부터 Supabase
 * RLS를 거쳐 본인 프로필을 돌려받는 전체 흐름이 실제로 동작하는지 확인하는 첫 번째 엔드포인트.
 * 나머지(summary, name/email/password/profile-image 변경)는 이 구조를 그대로 따라서 이어 만들면 된다.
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
}

package com.futuredrive.backend.supabase;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;

/**
 * Supabase PostgREST(테이블을 REST API로 노출해주는 Supabase의 DB 접근 계층)를 호출하는
 * 얇은 클라이언트.
 *
 * 서비스 롤 키는 여기서 절대 쓰지 않는다 — 호출한 사용자 본인의 JWT를 그대로 Authorization
 * 헤더로 실어 보내서, 프론트엔드가 Supabase를 직접 호출할 때와 똑같이 RLS(행 단위 보안)
 * 정책이 "본인 데이터만" 적용되게 한다. 권한 로직을 자바 쪽에 새로 만들지 않고, 이미 Supabase에
 * 만들어 둔 정책을 그대로 재사용하는 게 목적이다(CLAUDE.md 5번 항목: Spring Boot의 역할은
 * JWT 검증까지고, 그 이후 데이터 접근 권한은 Supabase RLS에 맡긴다).
 */
@Component
public class SupabaseRestClient {

  private final RestClient restClient;

  public SupabaseRestClient(
      @Value("${supabase.url}") String supabaseUrl,
      @Value("${supabase.anon-key}") String anonKey) {
    this.restClient = RestClient.builder()
        .baseUrl(supabaseUrl + "/rest/v1")
        .defaultHeader("apikey", anonKey)
        .build();
  }

  /** pathAndQuery 예: "/user?id=eq.&lt;uuid&gt;&amp;select=*" */
  public <T> T get(String pathAndQuery, String userJwt, ParameterizedTypeReference<T> responseType) {
    return restClient.get()
        .uri(pathAndQuery)
        .header("Authorization", "Bearer " + userJwt)
        .retrieve()
        .body(responseType);
  }

  public <T> T patch(String pathAndQuery, String userJwt, Object body, ParameterizedTypeReference<T> responseType) {
    return restClient.patch()
        .uri(pathAndQuery)
        .header("Authorization", "Bearer " + userJwt)
        // PATCH 기본값은 응답 바디가 비어있다 — 수정된 행을 그대로 돌려받으려면 이 헤더가 필요하다.
        .header("Prefer", "return=representation")
        .body(body)
        .retrieve()
        .body(responseType);
  }
}

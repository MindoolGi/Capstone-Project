package com.futuredrive.backend.supabase;

import java.net.URI;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.http.ResponseEntity;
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
  private final String restBaseUrl;

  public SupabaseRestClient(
      @Value("${supabase.url}") String supabaseUrl,
      @Value("${supabase.anon-key}") String anonKey) {
    this.restBaseUrl = supabaseUrl + "/rest/v1";
    this.restClient = RestClient.builder()
        .defaultHeader("apikey", anonKey)
        .build();
  }

  /**
   * pathAndQuery 예: "/user?id=eq.&lt;uuid&gt;&amp;select=*" — 필터 값에 한글 등 non-ASCII가
   * 들어가서 호출하는 쪽에서 이미 퍼센트 인코딩을 해둔 상태로 넘어올 수 있다. {@code .uri(String)}
   * 은 내부적으로 UriComponentsBuilder를 거치면서 이미 인코딩된 `%EA` 같은 시퀀스를 다시 한 번
   * 인코딩해버려(`%25EA`) 깨진다 — 그래서 직접 {@link URI#create}로 만든, 이미 완성된 URI를
   * 넘겨서 RestClient가 손대지 못하게 한다.
   */
  private URI uri(String pathAndQuery) {
    return URI.create(restBaseUrl + pathAndQuery);
  }

  public <T> T get(String pathAndQuery, String userJwt, ParameterizedTypeReference<T> responseType) {
    return restClient.get()
        .uri(uri(pathAndQuery))
        .header("Authorization", "Bearer " + userJwt)
        .retrieve()
        .body(responseType);
  }

  public <T> T patch(String pathAndQuery, String userJwt, Object body, ParameterizedTypeReference<T> responseType) {
    return restClient.patch()
        .uri(uri(pathAndQuery))
        .header("Authorization", "Bearer " + userJwt)
        // PATCH 기본값은 응답 바디가 비어있다 — 수정된 행을 그대로 돌려받으려면 이 헤더가 필요하다.
        .header("Prefer", "return=representation")
        .body(body)
        .retrieve()
        .body(responseType);
  }

  public void delete(String pathAndQuery, String userJwt) {
    restClient.delete()
        .uri(uri(pathAndQuery))
        .header("Authorization", "Bearer " + userJwt)
        .retrieve()
        .toBodilessEntity();
  }

  /**
   * 목록 조회용 — PostgREST가 Content-Range 응답 헤더로 돌려주는 전체 개수(count=exact)까지
   * 같이 받아온다. pathAndQuery에 limit/offset을 직접 넣어서 페이지네이션한다.
   */
  public <T> PagedResult<T> getPaged(
      String pathAndQuery, String userJwt, ParameterizedTypeReference<T> responseType) {
    ResponseEntity<T> response = restClient.get()
        .uri(uri(pathAndQuery))
        .header("Authorization", "Bearer " + userJwt)
        .header("Prefer", "count=exact")
        .retrieve()
        .toEntity(responseType);
    return new PagedResult<>(response.getBody(), parseTotal(response.getHeaders().getFirst("Content-Range")));
  }

  private static long parseTotal(String contentRange) {
    if (contentRange == null) return 0;
    String[] parts = contentRange.split("/");
    if (parts.length < 2) return 0;
    try {
      return Long.parseLong(parts[1]);
    } catch (NumberFormatException e) {
      return 0;
    }
  }

  public record PagedResult<T>(T items, long total) {}
}

package com.futuredrive.backend.supabase;

import java.net.URI;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.http.MediaType;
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
  private final String storageBaseUrl;

  public SupabaseRestClient(
      @Value("${supabase.url}") String supabaseUrl,
      @Value("${supabase.anon-key}") String anonKey) {
    this.restBaseUrl = supabaseUrl + "/rest/v1";
    this.storageBaseUrl = supabaseUrl + "/storage/v1";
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

  /** 결과가 필요 없는 단순 insert — resume_project 같은 중간테이블 연결에 쓴다. */
  public void insert(String pathAndQuery, String userJwt, Object body) {
    restClient.post()
        .uri(uri(pathAndQuery))
        .header("Authorization", "Bearer " + userJwt)
        .body(body)
        .retrieve()
        .toBodilessEntity();
  }

  /** insert 결과(특히 생성된 id)가 필요할 때 — techstack/certificate 같은 공유 어휘 get-or-create용. */
  public <T> T insertReturning(
      String pathAndQuery, String userJwt, Object body, ParameterizedTypeReference<T> responseType) {
    return restClient.post()
        .uri(uri(pathAndQuery))
        .header("Authorization", "Bearer " + userJwt)
        .header("Prefer", "return=representation")
        .body(body)
        .retrieve()
        .body(responseType);
  }

  /**
   * upsert — pathAndQuery에 {@code on_conflict=col1,col2}를 호출하는 쪽에서 직접 붙여야 한다.
   * project/usertech/usercertificate처럼 본인 소유 행이라 DO UPDATE를 써도 RLS 문제가 없는
   * 테이블에만 쓴다 — techstack/certificate 같은 공유 어휘 테이블엔 절대 쓰면 안 된다
   * (update 권한이 없어서 RLS 오류남 — {@link #insertReturning}로 get-or-create 패턴만 쓸 것).
   */
  public <T> T upsert(
      String pathAndQuery, String userJwt, Object body, ParameterizedTypeReference<T> responseType) {
    return restClient.post()
        .uri(uri(pathAndQuery))
        .header("Authorization", "Bearer " + userJwt)
        .header("Prefer", "resolution=merge-duplicates,return=representation")
        .body(body)
        .retrieve()
        .body(responseType);
  }

  /**
   * Supabase Storage에 파일을 업로드(있으면 덮어쓰기)한다. PostgREST(/rest/v1)가 아니라
   * 별도 API(/storage/v1)라 base URL이 다르다. x-upsert 헤더는 supabase-js의
   * {@code upload(path, file, { upsert: true })}와 동일한 효과 — 이미 있는 경로면 덮어쓴다.
   */
  public void uploadToStorage(String bucket, String path, String contentType, byte[] content, String userJwt) {
    restClient.post()
        .uri(URI.create(storageBaseUrl + "/object/" + bucket + "/" + path))
        .header("Authorization", "Bearer " + userJwt)
        .header("x-upsert", "true")
        .contentType(MediaType.parseMediaType(contentType))
        .body(content)
        .retrieve()
        .toBodilessEntity();
  }

  /** 버킷이 public이면 별도 서명 없이 바로 접근 가능한 URL — 네트워크 호출 없이 문자열만 조립한다. */
  public String publicStorageUrl(String bucket, String path) {
    return storageBaseUrl + "/object/public/" + bucket + "/" + path;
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

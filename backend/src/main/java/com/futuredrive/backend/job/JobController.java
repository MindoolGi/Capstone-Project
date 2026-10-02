package com.futuredrive.backend.job;

import com.futuredrive.backend.supabase.SupabaseRestClient;
import com.futuredrive.backend.supabase.SupabaseRestClient.PagedResult;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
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
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

/**
 * CLAUDE.md 4번 항목 "Job API" 그룹. 크롤링된(원티드) 채용공고를 읽기만 하는 엔드포인트라
 * User API의 PATCH들보다 단순하다 — 쓰기 로직 없이 PostgREST 필터링을 그대로 프록시한다.
 *
 * salary 필터는 CLAUDE.md 6번 항목의 경고를 그대로 따른다: 대부분의 공고가 연봉 비공개라
 * {@code salary IS NULL}인 경우가 많아서, "연봉 N 이상"을 곧이곧대로 걸면 비공개 공고가
 * 전부 사라진다. 그래서 {@code salary IS NULL OR salary >= N}으로 비공개 공고는 제외하지
 * 않는다.
 */
@RestController
@RequestMapping("/jobs")
public class JobController {

  private static final String LIST_SELECT =
      "id,title,category,address,salary,career,is_closed,due_date,url,"
          + "company(name,industry),jobtech(techstack(name))";
  private static final String DETAIL_SELECT =
      "id,title,category,address,salary,description,career,status,is_closed,due_date,url,"
          + "company_tags,posted_at,company(name,industry),jobtech(techstack(name))";

  private final SupabaseRestClient supabase;

  public JobController(SupabaseRestClient supabase) {
    this.supabase = supabase;
  }

  @GetMapping
  public Map<String, Object> list(
      @AuthenticationPrincipal Jwt jwt,
      @RequestParam(required = false) String category,
      @RequestParam(required = false) String address,
      @RequestParam(required = false) Integer salary,
      @RequestParam(required = false) String keyword,
      @RequestParam(defaultValue = "0") int page,
      @RequestParam(defaultValue = "20") int size) {
    String token = jwt.getTokenValue();

    StringBuilder qs = new StringBuilder("/job?select=")
        .append(LIST_SELECT)
        .append("&source=eq.wanted&is_closed=eq.false&order=id.desc")
        .append("&limit=").append(size)
        .append("&offset=").append(page * size);

    if (category != null && !category.isBlank()) {
      qs.append("&category=eq.").append(encode(sanitize(category)));
    }
    if (address != null && !address.isBlank()) {
      qs.append("&address=ilike.*").append(encode(sanitize(address))).append('*');
    }

    List<String> orGroups = new ArrayList<>();
    if (salary != null) {
      orGroups.add("salary.is.null,salary.gte." + salary);
    }
    if (keyword != null && !keyword.isBlank()) {
      String kw = encode(sanitize(keyword));
      List<Map<String, Object>> matchedCompanies = supabase.get(
          "/company?select=id&name=ilike.*" + kw + "*",
          token, new ParameterizedTypeReference<>() {});
      String orExpr = "title.ilike.*" + kw + "*";
      List<String> companyIds = matchedCompanies.stream()
          .map(row -> String.valueOf(row.get("id")))
          .toList();
      if (!companyIds.isEmpty()) {
        orExpr += ",company_id.in.(" + String.join(",", companyIds) + ")";
      }
      orGroups.add(orExpr);
    }
    if (orGroups.size() == 1) {
      qs.append("&or=(").append(orGroups.get(0)).append(')');
    } else if (orGroups.size() > 1) {
      String wrapped = orGroups.stream()
          .map(group -> "or(" + group + ")")
          .collect(Collectors.joining(","));
      qs.append("&and=(").append(wrapped).append(')');
    }

    PagedResult<List<Map<String, Object>>> result = supabase.getPaged(
        qs.toString(), token, new ParameterizedTypeReference<>() {});

    Map<String, Object> body = new LinkedHashMap<>();
    body.put("items", result.items());
    body.put("total", result.total());
    body.put("page", page);
    body.put("size", size);
    return body;
  }

  @GetMapping("/{jobId}")
  public Map<String, Object> detail(@AuthenticationPrincipal Jwt jwt, @PathVariable long jobId) {
    List<Map<String, Object>> rows = supabase.get(
        "/job?select=" + DETAIL_SELECT + "&id=eq." + jobId,
        jwt.getTokenValue(), new ParameterizedTypeReference<>() {});
    return rows.isEmpty() ? Map.of() : rows.get(0);
  }

  /** PostgREST의 or()/and() 필터 문법과 충돌하는 문자를 제거한다 (AdminJobs.jsx와 동일한 처리). */
  private static String sanitize(String value) {
    return value.replaceAll("[%,()*]", "");
  }

  private static String encode(String value) {
    // URLEncoder는 공백을 '+'로 인코딩하는데(application/x-www-form-urlencoded 관례),
    // 우리가 직접 조립하는 쿼리 문자열은 URI.create()로 그대로 전송되기 때문에 '+'가 공백으로
    // 해석된다는 보장이 없다 — '%20'으로 명시해서 모호함을 없앤다.
    return URLEncoder.encode(value, StandardCharsets.UTF_8).replace("+", "%20");
  }
}

package com.futuredrive.backend.config;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.annotation.web.configurers.AbstractHttpConfigurer;
import org.springframework.security.oauth2.jose.jws.SignatureAlgorithm;
import org.springframework.security.oauth2.jwt.JwtDecoder;
import org.springframework.security.oauth2.jwt.NimbusJwtDecoder;
import org.springframework.security.web.SecurityFilterChain;

/**
 * Spring Boot의 인증 역할은 Supabase가 발급한 JWT를 검증해서 사용자를 식별하는 것뿐이다
 * (CLAUDE.md 5번 항목). 로그인/회원가입 자체는 프론트엔드가 Supabase Auth로 직접 처리하고,
 * 여기서는 그렇게 발급된 토큰이 진짜인지만 확인한다.
 */
@Configuration
public class SecurityConfig {

  @Bean
  public SecurityFilterChain filterChain(HttpSecurity http) throws Exception {
    http
        // 세션 없는 토큰 기반 API라 쿠키를 안 쓴다 — CSRF 보호가 막는 대상(쿠키 자동 전송
        // 악용)이 애초에 해당 없어서 꺼둔다.
        .csrf(AbstractHttpConfigurer::disable)
        .authorizeHttpRequests(auth -> auth
            .requestMatchers("/ping").permitAll()
            .anyRequest().authenticated())
        .oauth2ResourceServer(oauth2 -> oauth2.jwt(jwt -> {}));
    return http.build();
  }

  /**
   * jwk-set-uri 프로퍼티만으로 자동 구성되는 기본 디코더는 RS256을 기대한다 — Supabase는
   * ES256(비대칭 타원곡선) 서명을 쓰기 때문에 그 기본값으로는 "Another algorithm expected"
   * 에러로 전부 거부당한다. 알고리즘을 명시해서 디코더를 직접 만들어야 한다.
   */
  @Bean
  public JwtDecoder jwtDecoder(@Value("${spring.security.oauth2.resourceserver.jwt.jwk-set-uri}") String jwkSetUri) {
    return NimbusJwtDecoder.withJwkSetUri(jwkSetUri)
        .jwsAlgorithm(SignatureAlgorithm.ES256)
        .build();
  }
}

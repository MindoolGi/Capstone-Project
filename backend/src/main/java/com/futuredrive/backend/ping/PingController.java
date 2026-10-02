package com.futuredrive.backend.ping;

import java.util.Map;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

/** 서버가 떠 있는지, 인증 없이 확인용(헬스체크). */
@RestController
public class PingController {

  @GetMapping("/ping")
  public Map<String, String> ping() {
    return Map.of("status", "ok");
  }
}

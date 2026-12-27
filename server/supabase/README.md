# 회원 로그인·저장 서버 (Supabase)

앱의 `index.html`에 있는 `ACCT`의 `url`·`key`·`terms`·`privacy` 중 하나라도 비어 있으면 '내 계정'은 보이지 않는다.

**실제 서버 확인(2026-12-27):** Google·카카오 로그인 화면이 열리고, 허용한 주소로만 돌아오며, 로그인 없이는 표를 못 읽는다. 실제 계정으로 로그인·저장·탈퇴는 아직 해 보지 않았다. 카카오는 `account_email`을 요청하므로 동의 항목이 없으면 거절될 수 있다. 앱 쪽은 흉내 낸 서버로(`test/qa_account.py`), 네이버 함수는 흉내 낸 네이버로(`test/qa_naver_userinfo.js`) 시험했다.
네이버 버튼은 꺼 두었다(서버에 제공자가 없음, 2026-12-27). 5번을 마친 뒤 `ACCT.providers`에 `'custom:naver'`를 더한다.

## 켜기 전에 끝낼 것
- 가입 동의 화면은 만들었다. 문구는 초안이니 법률 검토를 받고, 약관을 바꾸면 `AGREE_VER`와 `schema.sql`의 `c.version >= 1`을 함께 올린다.
- 동의하지 않고 창만 닫은 계정은 `schema.sql` 끝의 예약 작업이 7일 뒤 지운다. 켠 뒤 `select * from cron.job;`으로 등록됐는지 확인한다.
- Authentication → Audit Logs에서 'Write audit logs to the database'를 **끈다**(방침의 접속 기록 1일과 맞추려고).
- 이용약관·개인정보처리방침 공개 주소 → `ACCT.terms`·`ACCT.privacy`. `store/스토어_등록_자료.md`의 "서버를 운영하지 않으며 수집하지 않는다"를 고친다.
- 스토어 데이터 보안 답변, 웹에서 계정 삭제를 요청하는 길.
- 위치정보법 신고 대상인지 확인(좌표가 든 기록을 서버에 저장한다).

## 만들기
1. Supabase 프로젝트를 서울 지역으로 만든다.
2. SQL Editor에서 `schema.sql` 실행.
3. Authentication → URL Configuration → Redirect URLs에 `fishmap://auth`와 `https://eastman0407.github.io/fishmap-web/` 추가.
4. Google·카카오: Authentication → Providers에서 켜고, 각 개발자 사이트의 콜백 주소에 화면에 나온 Supabase 콜백을 넣는다.
   카카오는 이메일 동의 항목이 필요할 수 있다(비즈 앱).
5. 네이버 (네이버는 Supabase에 기본으로 없어 '사용자 지정 제공자'로 붙인다. 무료 요금제는 3개까지)
   1. 함수 올리기: `supabase functions deploy naver-userinfo --no-verify-jwt`
      (대시보드의 Edge Functions에서 `functions/naver-userinfo/index.ts`를 붙여넣고 JWT 확인을 꺼도 된다).
   2. Authentication → Providers → New Provider → Manual configuration (OAuth2)
      - 식별자 `custom:naver`, 이름 `네이버`
      - Authorization URL `https://nid.naver.com/oauth2.0/authorize`
      - Token URL `https://nid.naver.com/oauth2.0/token`
      - Userinfo URL `https://<프로젝트>.supabase.co/functions/v1/naver-userinfo`
      - Client ID·Secret: 네이버 개발자센터에서 받은 것
      - **Email optional 켜기**(`email_optional`). 함수가 이메일을 넘기지 않는다.
   3. 만들기 화면의 Callback URL을 네이버 개발자센터의 Callback URL에 넣는다.
   4. 로그인 뒤 토큰 단계에서 실패하면 이 제공자의 PKCE(`pkce_enabled`)를 끄고 다시 해 본다(네이버의 지원 여부를 확인하지 못했다).
   5. 네이버는 검수를 받아야 일반 회원이 로그인할 수 있다. 그전에는 개발자센터에 등록한 아이디만 된다.
      버튼 모양(색·로고)은 개발자센터의 디자인 가이드를 따른다.
   참고: https://supabase.com/docs/guides/auth/custom-oauth-providers
6. Project Settings → API의 주소와 **anon(publishable) 키**를 `ACCT`에 넣는다.
   `service_role`(secret) 키와 각 사의 Client Secret은 앱·저장소·채팅에 넣지 않는다.

## 저장 방식
- 올리는 것: 백업 묶음에서 사진과 API 키를 뺀 것(자리·기록·쉬어간 날·바닥 수심·설정).
- 로그인·앱 열기·저장 단추: 다른 폰이 올린 것이 있으면 합친 뒤 올린다. 화면을 내릴 때: 올리기만 한다.
- 한계: 두 폰을 번갈아 쓰면 한쪽에서 지운 자리·기록이 다시 나타날 수 있다.

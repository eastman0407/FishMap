# 회원 로그인·저장 서버 (Supabase)

앱의 `index.html`에 있는 `ACCT`의 `url`·`key`가 비어 있으면 '내 계정'은 보이지 않는다.

**아직 실제 서버로 확인한 적이 없다.** 앱 쪽은 흉내 낸 서버로만 시험했다(`test/qa_account.py`).

## 켜기 전에 끝낼 것
- 처음 가입할 때의 약관·개인정보 동의 화면(만 14세 확인) — 아직 안 만들었다.
- 이용약관·개인정보처리방침 공개 주소 → `ACCT.terms`·`ACCT.privacy`. `store/스토어_등록_자료.md`의 "서버를 운영하지 않으며 수집하지 않는다"를 고친다.
- 스토어 데이터 보안 답변, 웹에서 계정 삭제를 요청하는 길.
- 위치정보법 신고 대상인지 확인(좌표가 든 기록을 서버에 저장한다).

## 만들기
1. Supabase 프로젝트를 서울 지역으로 만든다.
2. SQL Editor에서 `schema.sql` 실행.
3. Authentication → URL Configuration → Redirect URLs에 `fishmap://auth`와 `https://eastman0407.github.io/fishmap-web/` 추가.
4. Google·카카오: Authentication → Providers에서 켜고, 각 개발자 사이트의 콜백 주소에 화면에 나온 Supabase 콜백을 넣는다.
   카카오는 이메일 동의 항목이 필요할 수 있다(비즈 앱).
5. 네이버: `supabase functions deploy naver-userinfo --no-verify-jwt` 뒤 사용자 지정 OAuth 제공자를 추가한다.
   식별자 `custom:naver`, 인증 `https://nid.naver.com/oauth2.0/authorize`, 토큰 `https://nid.naver.com/oauth2.0/token`,
   회원 정보는 위 함수 주소, 이메일 없이 허용. 그 뒤 `ACCT.providers`에 `'custom:naver'`를 넣는다.
   참고: https://supabase.com/docs/guides/auth/custom-oauth-providers
6. Project Settings → API의 주소와 **anon(publishable) 키**를 `ACCT`에 넣는다.
   `service_role`(secret) 키와 각 사의 Client Secret은 앱·저장소·채팅에 넣지 않는다.

## 저장 방식
- 올리는 것: 백업 묶음에서 사진과 API 키를 뺀 것(자리·기록·쉬어간 날·바닥 수심·설정).
- 로그인·앱 열기·저장 단추: 다른 폰이 올린 것이 있으면 합친 뒤 올린다. 화면을 내릴 때: 올리기만 한다.
- 한계: 두 폰을 번갈아 쓰면 한쪽에서 지운 자리·기록이 다시 나타날 수 있다.

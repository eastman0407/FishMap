// 네이버 회원 정보는 { response: {...} }로 한 겹 감싸 온다. Supabase 사용자 지정 제공자가 읽게 풀어 준다.
// 이메일은 일부러 넘기지 않는다: 같은 이메일의 다른 계정과 저절로 합쳐지지 않게.
Deno.serve(async (req) => {
  const auth = req.headers.get("Authorization");
  if (!auth?.startsWith("Bearer ")) return new Response("unauthorized", { status: 401 });
  const r = await fetch("https://openapi.naver.com/v1/nid/me", { headers: { Authorization: auth } });
  const me = (await r.json().catch(() => null))?.response;
  if (!r.ok || !me?.id) return new Response("unauthorized", { status: 401 });
  return Response.json({ sub: String(me.id), name: me.name ?? me.nickname ?? "회원" });
});

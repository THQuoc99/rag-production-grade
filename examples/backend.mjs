// Node.js 20+, server-side only. A BFF must obtain the correct reader token per user.
export async function ask({ question, token, baseUrl, collection = 'default' }) {
  if (!token) throw new Error('Missing scoped reader credential');
  const response = await fetch(new URL('/v1/answers', baseUrl), {
    method: 'POST',
    redirect: 'error',
    headers: { 'content-type': 'application/json', authorization: 'Bearer ' + token },
    body: JSON.stringify({ question, collection, mode: 'hybrid' }),
    signal: AbortSignal.timeout(60000)
  });
  if (!response.ok) {
    return { status: 'fallback', requestId: response.headers.get('x-request-id') };
  }
  const data = await response.json();
  return { status: data.status, answerId: data.answer_id, claims: data.claims, sources: data.sources };
}

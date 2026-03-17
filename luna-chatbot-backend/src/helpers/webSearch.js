import fetch from 'node-fetch';
import env from '../config/env.js';

const GOOGLE_SEARCH_URL = 'https://www.googleapis.com/customsearch/v1';
const DEFAULT_RESULT_COUNT = 5;

function normalizeResults(items = []) {
  return items
    .filter((item) => item && typeof item === 'object')
    .map((item) => ({
      title: typeof item.title === 'string' ? item.title : null,
      url: typeof item.link === 'string' ? item.link : null,
      snippet: typeof item.snippet === 'string' ? item.snippet : '',
      displayLink: typeof item.displayLink === 'string' ? item.displayLink : ''
    }))
    .filter((result) => Boolean(result.url));
}

export async function searchWeb(query, options = {}) {
  const apiKey = env.GOOGLE_API_KEY;
  const cseId = env.GOOGLE_CSE_ID;

  if (!apiKey || !cseId) {
    console.warn('[webSearch] Missing GOOGLE_API_KEY or GOOGLE_CSE_ID; skipping web search.');
    return [];
  }

  const trimmedQuery = typeof query === 'string' ? query.trim() : '';
  if (!trimmedQuery) return [];

  const requestedCount = Number.isFinite(options.num) ? options.num : DEFAULT_RESULT_COUNT;
  const num = Math.min(Math.max(requestedCount, 1), 10);

  const params = new URLSearchParams({
    key: apiKey,
    cx: cseId,
    q: trimmedQuery,
    num: String(num),
    safe: 'active'
  });

  try {
    const response = await fetch(`${GOOGLE_SEARCH_URL}?${params.toString()}`);
    if (!response.ok) {
      console.warn('[webSearch] Google API request failed:', response.status, response.statusText);
      return [];
    }

    const data = await response.json().catch(() => null);
    if (!data || !Array.isArray(data.items)) {
      return [];
    }

    return normalizeResults(data.items);
  } catch (error) {
    console.error('[webSearch] Failed to fetch web results:', error);
    return [];
  }
}

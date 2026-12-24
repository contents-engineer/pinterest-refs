// Collect pins from a Pinterest grid (board, section, or search results).
// Works with ego-browser, playwriter, and standard Playwright Page objects.
//
// Example (ESM inside a Node runner):
//   import { pathToFileURL } from 'node:url'
//   const { collectAll, collectStep, readVisiblePins } = await import(
//     pathToFileURL('/path/to/pinterest-refs/scripts/collect.mjs').href
//   )
//
// Pinterest uses virtual scrolling and removes off-screen pins from the DOM.
// Collect pins after each scroll increment and merge them by pin ID.

export function readVisiblePins() {
  // Scope to the board or section feed so lower-page recommendation pins are excluded.
  const feed = document.querySelector(
    '[data-test-id="board-feed"], [data-test-id="section-feed"], [data-test-id="board-section-feed"]',
  )
  const root = feed || document
  const out = []
  for (const el of root.querySelectorAll('[data-test-id="pin"]')) {
    if (
      el.closest &&
      el.closest(
        '[data-test-id*="more-ideas"], [data-test-id*="related"], [data-test-id*="ideas-for"]',
      )
    ) {
      continue
    }
    const link = el.querySelector('a[href*="/pin/"]')
    const img = el.querySelector('img')
    if (!link || !img) continue
    const id =
      el.getAttribute('data-test-pin-id') ||
      (link.getAttribute('href').match(/\/pin\/([^/]+)/) || [])[1]
    if (!id) continue
    const urls = (img.getAttribute('srcset') || '')
      .split(',')
      .map((s) => s.trim().split(' ')[0])
      .filter(Boolean)
    // Some older pins return 403 for certain sizes, so keep fallbacks in order.
    const images = ['/736x/', '/originals/', '/474x/', '/236x/']
      .map((size) => urls.find((u) => u.includes(size)))
      .concat(img.src)
      .filter((u, i, all) => u && u.startsWith('https://i.pinimg.com/') && all.indexOf(u) === i)
    if (!images.length) continue
    const title = (link.getAttribute('aria-label') || '')
      .replace(/\s*(핀 페이지|pin page)$/i, '')
      .trim()
    out.push({ id, pin: `https://www.pinterest.com/pin/${id}/`, images, title })
  }
  const onLoginPath = /^\/(login|signin)(\/|$)/i.test(location.pathname || '')
  const blockingModal = Boolean(
    document.querySelector(
      '[data-test-id="fullPageSignupModal"], [data-test-id="full-page-signup"], [data-test-id="giftWrap"]',
    ),
  )
  const emptyWithAuthForm =
    out.length === 0 &&
    Boolean(document.querySelector('input[type="password"], [data-test-id*="login-modal"]'))
  const authWall = onLoginPath || blockingModal || emptyWithAuthForm
  return { pins: out, scopedToBoard: Boolean(feed), authWall, url: location.href }
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms))
}

export async function collectStep({
  page,
  store,
  steps = 4,
  max = 200,
  waitMs = 700,
  wheelOptions,
} = {}) {
  const vp = await page.evaluate(() => ({
    w: window.innerWidth || 1280,
    h: window.innerHeight || 900,
    url: location.href,
  }))
  const deltaY = Math.max(400, Math.round(vp.h * 0.85))
  if (wheelOptions) {
    await page.mouse.move(Math.round(vp.w / 2), Math.round(vp.h / 2), {
      label: 'focus pinterest grid',
    })
  }

  let added = 0
  let scopedToBoard = false
  let authWall = false
  let url = vp.url || ''
  for (let i = 0; i < steps && Object.keys(store).length < max; i++) {
    const res = await page.evaluate(readVisiblePins)
    scopedToBoard = Boolean(res.scopedToBoard)
    authWall = Boolean(res.authWall)
    url = res.url || url
    for (const p of res.pins) {
      if (Object.keys(store).length >= max) break
      if (!store[p.id]) {
        store[p.id] = { order: Object.keys(store).length + 1, ...p }
        added++
      }
    }
    if (authWall) break
    if (wheelOptions) {
      await page.mouse.wheel(0, deltaY, wheelOptions)
    } else {
      await page.mouse.wheel(0, deltaY)
    }
    await sleep(waitMs)
  }

  const count = Object.keys(store).length
  return { count, added, scopedToBoard, authWall, done: count >= max, url }
}

export async function collectAll({
  page,
  max = 200,
  stepsPerRound = 4,
  maxIdleRounds = 2,
  waitMs = 700,
  wheelOptions,
} = {}) {
  const store = {}
  let idleRounds = 0
  let scopedToBoard = false
  let authWall = false
  let done = false
  let url = ''

  while (idleRounds < maxIdleRounds && !done) {
    const res = await collectStep({
      page,
      store,
      steps: stepsPerRound,
      max,
      waitMs,
      wheelOptions,
    })
    scopedToBoard = res.scopedToBoard
    authWall = Boolean(res.authWall)
    done = res.done
    url = res.url || url
    if (authWall) break
    if (res.added === 0) {
      idleRounds++
    } else {
      idleRounds = 0
    }
  }

  const count = Object.keys(store).length
  return { pins: store, count, scopedToBoard, authWall, done, url }
}

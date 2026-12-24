import assert from 'node:assert/strict'
import test from 'node:test'

import { collectAll, readVisiblePins } from '../skills/pinterest-refs/scripts/collect.mjs'

function runSerializedReadVisiblePins(mockDocument, mockLocation) {
  const fn = new Function(
    'document',
    'location',
    `return (${readVisiblePins.toString()})()`,
  )
  return fn(mockDocument, mockLocation)
}

function makePinElement({ id, title = `Pin ${id}`, excludedAncestor = null }) {
  const link = {
    getAttribute(name) {
      if (name === 'href') return `/pin/${id}/`
      if (name === 'aria-label') return `${title} pin page`
      return null
    },
  }
  const img = {
    src: `https://i.pinimg.com/474x/ab/cd/${id}.jpg`,
    getAttribute(name) {
      if (name === 'srcset') {
        return `https://i.pinimg.com/236x/ab/cd/${id}.jpg 236w, https://i.pinimg.com/736x/ab/cd/${id}.jpg 736w`
      }
      return null
    },
  }
  return {
    getAttribute(name) {
      if (name === 'data-test-pin-id') return String(id)
      return null
    },
    querySelector(selector) {
      if (selector === 'a[href*="/pin/"]') return link
      if (selector === 'img') return img
      return null
    },
    closest(selector) {
      if (!excludedAncestor) return null
      const patterns = selector
        .split(',')
        .map((part) => {
          const m = part.match(/data-test-id\*="([^"]+)"/)
          return m ? m[1] : null
        })
        .filter(Boolean)
      return patterns.some((token) => excludedAncestor.includes(token)) ? {} : null
    },
  }
}

function makeMockPage({
  pins = [],
  feedSelector = null,
  locationHref = 'https://www.pinterest.com/user/board/',
  pathname = '/user/board/',
  authSelectors = [],
  pageSize = 20,
}) {
  let cursor = 0
  let wheelCalls = 0
  const evaluate = async (fn) => {
    if (fn === readVisiblePins) {
      const slice = pins.slice(cursor, cursor + pageSize)
      const mockDocument = {
        querySelector(selector) {
          if (selector.includes('board-feed') && feedSelector) {
            const matched = selector
              .split(',')
              .map((s) => s.trim())
              .some((s) => s === `[data-test-id="${feedSelector}"]`)
            if (matched) {
              return {
                querySelectorAll(inner) {
                  return inner === '[data-test-id="pin"]' ? slice : []
                },
              }
            }
          }
          const matchedAuth = authSelectors.some((token) => selector.includes(token))
          return matchedAuth ? {} : null
        },
        querySelectorAll(selector) {
          return selector === '[data-test-id="pin"]' ? slice : []
        },
      }
      return runSerializedReadVisiblePins(mockDocument, {
        href: locationHref,
        pathname,
      })
    }
    return new Function(
      'window',
      'location',
      `return (${fn.toString()})()`,
    )({ innerWidth: 1280, innerHeight: 900 }, { href: locationHref, pathname })
  }

  return {
    getWheelCalls() {
      return wheelCalls
    },
    evaluate,
    mouse: {
      async move() {},
      async wheel() {
        wheelCalls++
        if (cursor < pins.length) {
          cursor = Math.min(pins.length, cursor + pageSize)
        }
      },
    },
  }
}

test('section-feed scopes to board and document fallback excludes recommendation pins', () => {
  const validPin = makePinElement({ id: '1' })
  const moreIdeasPin = makePinElement({ id: '2', excludedAncestor: 'more-ideas-feed' })
  const relatedPin = makePinElement({ id: '3', excludedAncestor: 'related-pins' })

  const sectionDoc = {
    querySelector(selector) {
      if (selector.includes('section-feed')) {
        return {
          querySelectorAll(inner) {
            return inner === '[data-test-id="pin"]' ? [validPin] : []
          },
        }
      }
      return null
    },
    querySelectorAll() {
      return []
    },
  }
  const sectionRes = runSerializedReadVisiblePins(sectionDoc, {
    href: 'https://www.pinterest.com/user/board/section/',
    pathname: '/user/board/section/',
  })
  assert.equal(sectionRes.scopedToBoard, true)
  assert.equal(sectionRes.pins.length, 1)
  assert.equal(sectionRes.pins[0].id, '1')

  const fallbackDoc = {
    querySelector() {
      return null
    },
    querySelectorAll(selector) {
      return selector === '[data-test-id="pin"]' ? [validPin, moreIdeasPin, relatedPin] : []
    },
  }
  const fallbackRes = runSerializedReadVisiblePins(fallbackDoc, {
    href: 'https://www.pinterest.com/user/board/section/',
    pathname: '/user/board/section/',
  })
  assert.equal(fallbackRes.scopedToBoard, false)
  assert.deepEqual(
    fallbackRes.pins.map((p) => p.id),
    ['1'],
  )
})

test('detects authWall on login path and blocking modals and stops collectAll immediately', async () => {
  const loginPathRes = runSerializedReadVisiblePins(
    {
      querySelector() {
        return null
      },
      querySelectorAll() {
        return []
      },
    },
    {
      href: 'https://www.pinterest.com/login/',
      pathname: '/login/',
    },
  )
  assert.equal(loginPathRes.authWall, true)

  for (const modalId of ['fullPageSignupModal', 'giftWrap']) {
    const modalDoc = {
      querySelector(selector) {
        return selector.includes(modalId) ? {} : null
      },
      querySelectorAll() {
        return []
      },
    }
    const modalRes = runSerializedReadVisiblePins(modalDoc, {
      href: 'https://www.pinterest.com/user/board/',
      pathname: '/user/board/',
    })
    assert.equal(modalRes.authWall, true, `expected authWall for ${modalId}`)
  }

  const page = makeMockPage({
    pins: [],
    feedSelector: 'board-feed',
    authSelectors: ['fullPageSignupModal'],
  })
  const result = await collectAll({ page, waitMs: 1 })
  assert.equal(result.authWall, true)
  assert.equal(page.getWheelCalls(), 0)
})

test('collectAll defaults to max 200 and respects explicit max 60', async () => {
  const pins = Array.from({ length: 75 }, (_, idx) => makePinElement({ id: String(idx + 1) }))

  const defaultPage = makeMockPage({
    pins,
    feedSelector: 'board-feed',
    pageSize: 20,
  })
  const defaultRes = await collectAll({ page: defaultPage, waitMs: 1 })
  assert.equal(defaultRes.count, 75)
  assert.equal(defaultRes.done, false)

  const cappedPage = makeMockPage({
    pins,
    feedSelector: 'board-feed',
    pageSize: 20,
  })
  const cappedRes = await collectAll({ page: cappedPage, max: 60, waitMs: 1 })
  assert.equal(cappedRes.count, 60)
  assert.equal(cappedRes.done, true)
})

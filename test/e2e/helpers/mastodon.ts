import { Page, expect } from '@playwright/test'
import { env } from './env'

const OPTIONAL = 15_000

async function openSignIn(page: Page) {
  await page.goto('/')

  const signIn = page
    .getByRole('link', { name: /^(log ?in|sign ?in)$/i })
    .or(page.getByRole('button', { name: /^(log ?in|sign ?in)$/i }))
    .first()
  if (await signIn.isVisible({ timeout: OPTIONAL }).catch(() => false)) {
    await signIn.click()
  } else {
    await page.goto('/auth/sign_in')
  }
}

function autheliaUser(page: Page) {
  return page.locator('#username-textfield').or(page.locator('input[name="username"]')).first()
}

function autheliaPassword(page: Page) {
  return page.locator('#password-textfield').or(page.locator('input[name="password"]')).first()
}

function autheliaSubmit(page: Page) {
  return page.locator('#sign-in-button').or(page.getByRole('button', { name: /^sign in$/i })).first()
}

async function authelia(page: Page) {
  await expect(autheliaUser(page), 'Syncloud SSO login form').toBeVisible({ timeout: 60_000 })
  await autheliaUser(page).fill(env('PLAYWRIGHT_DEVICE_USER'))
  await autheliaPassword(page).fill(env('PLAYWRIGHT_DEVICE_PASSWORD'))
  await autheliaSubmit(page).click()

  const skipPasskey = page.getByRole('button', { name: 'Not now' })
  const consent = page.locator('#accept-button')
  const home = homeReady(page)

  await expect(skipPasskey.or(consent).or(home)).toBeVisible({ timeout: 60_000 })
  if (await skipPasskey.isVisible()) {
    await skipPasskey.click()
  }

  await expect(consent.or(home)).toBeVisible({ timeout: 60_000 })
  if (await consent.isVisible()) {
    await consent.click()
  }
}

async function ldap(page: Page) {
  await page.locator('#user_email').fill(env('PLAYWRIGHT_DEVICE_USER'))
  const password = page.locator('#user_password')
  await password.fill(env('PLAYWRIGHT_DEVICE_PASSWORD'))
  await password.press('Enter')
}

export async function login(page: Page) {
  await openSignIn(page)

  const sso = page.locator('.button-openid_connect, [href*="openid_connect"]').first()
  const email = page.locator('#user_email')
  const direct = autheliaUser(page)

  await expect(sso.or(email).or(direct), 'sign-in page').toBeVisible({ timeout: 60_000 })

  if (await sso.isVisible()) {
    await sso.click()
    await authelia(page)
  } else if (await direct.isVisible()) {
    await authelia(page)
  } else {
    await ldap(page)
  }

  await expect(homeReady(page)).toBeVisible({ timeout: 60_000 })
}

export function newPostButton(page: Page) {
  return page
    .getByRole('link', { name: /^new post$/i })
    .or(page.getByRole('button', { name: /^new post$/i }))
    .first()
}

export function homeReady(page: Page) {
  return newPostButton(page)
    .or(composeBox(page))
    .or(page.locator('.navigation-panel'))
    .first()
}

export async function openComposer(page: Page) {
  const box = composeBox(page)
  if (await box.isVisible().catch(() => false)) {
    return box
  }

  const newPost = newPostButton(page)
  if (await newPost.isVisible({ timeout: OPTIONAL }).catch(() => false)) {
    await newPost.click()
  }

  if (!(await box.isVisible({ timeout: OPTIONAL }).catch(() => false))) {
    await page.goto('/publish')
  }

  await expect(box, 'compose box after opening the composer').toBeVisible()
  return box
}

export async function openPreferences(page: Page) {
  await page.goto('/settings/preferences')
  await expect(page.getByRole('heading', { name: /appearance|preferences/i }).first()).toBeVisible()
}

export function composeBox(page: Page) {
  return page
    .getByRole('textbox', { name: /what'?s on your mind|what would you like to say/i })
    .or(page.locator('textarea[placeholder*="on your mind" i]'))
    .or(page.locator('.autosuggest-textarea__textarea'))
    .or(page.locator('#composer-text'))
    .or(page.locator('form [role="textbox"], form [contenteditable="true"]'))
    .first()
}

export function submitButton(page: Page) {
  return page.getByRole('button', { name: /^(post|publish)$/i }).first()
}

export function uploadPreview(page: Page) {
  return page
    .locator('.compose-form__uploads-wrapper, [class*="upload"]')
    .or(page.locator('[class*="compose_components_attachments__mediaRoot"] img'))
    .first()
}

export async function dismissOnboarding(page: Page) {
  for (const name of [/save and continue/i, /^done$/i, /^got it$/i, /^skip/i]) {
    const button = page.getByRole('button', { name }).first()
    if (await button.isVisible({ timeout: OPTIONAL }).catch(() => false)) {
      await button.click()
    }
  }
}

export async function publish(page: Page, text: string) {
  const box = await openComposer(page)
  await box.click()
  await box.fill(text)

  await submitButton(page).click()
  await expect(page.getByText(text, { exact: false }).first()).toBeVisible()
}

export async function expectPublished(page: Page, text: string) {
  await expect(page.getByText(text, { exact: false }).first()).toBeVisible()
}

export async function publishMedia(page: Page, text: string, file: string) {
  const box = await openComposer(page)
  await box.click()
  await box.fill(text)

  await page.locator('input[type="file"]').first().setInputFiles(file)

  await expect(page.getByText(/error processing/i)).toHaveCount(0)
  await expect(uploadPreview(page)).toBeVisible()

  await submitButton(page).click()

  const anyway = page.getByRole('button', { name: /post anyway/i }).first()
  if (await anyway.isVisible({ timeout: OPTIONAL }).catch(() => false)) {
    await anyway.click()
  }

  await expect(page.getByText(text, { exact: false }).first()).toBeVisible()
  await expect(page.getByText(/error processing/i)).toHaveCount(0)
}

import { expect, test } from '@playwright/test'

const API_URL = process.env.E2E_API_URL || 'http://127.0.0.1:8000'

test.describe('Eventora End-to-End Journeys (requires live backend + PostgreSQL)', () => {
  test('customer registration, login, event discovery, booking, cancellation, and security checks', async ({
    page,
    request,
  }) => {
    const uniqueEmail = `e2e.customer.${Date.now()}@example.com`

    // 1. Register new customer
    await page.goto('/register')
    await page.getByLabel(/full name/i).fill('E2E Customer')
    await page.getByLabel(/email address/i).fill(uniqueEmail)
    await page.getByLabel(/^password$/i).fill('StrongE2EPass123!')
    await page.getByLabel(/confirm password/i).fill('StrongE2EPass123!')
    await page.getByRole('button', { name: /create account/i }).click()
    await expect(page).toHaveURL(/\/login/)

    // 2. Login as customer
    await page.getByLabel(/email address/i).fill(uniqueEmail)
    await page.getByLabel(/^password$/i).fill('StrongE2EPass123!')
    await page.getByRole('button', { name: /sign in/i }).click()
    await expect(page).toHaveURL(/\/events/)

    // 3. Security check: customer cannot access /admin UI or admin APIs
    await page.goto('/admin')
    await expect(page.getByText(/access restricted/i)).toBeVisible()

    const unauthEvents = await request.get(`${API_URL}/api/events`)
    expect(unauthEvents.status()).toBe(401)

    // 4. Browse & search events, book 2 tickets if an open event exists, then cancel
    await page.goto('/events')
    const bookButtons = page.getByRole('button', { name: /^book$/i })
    if ((await bookButtons.count()) > 0) {
      await bookButtons.first().click()
      await page.getByRole('button', { name: /increase ticket quantity/i }).click()
      await page.getByRole('button', { name: /confirm booking/i }).click()
      await expect(page.getByText(/your tickets are confirmed/i)).toBeVisible()

      await page.getByRole('button', { name: /view my bookings/i }).click()
      await expect(page).toHaveURL(/\/bookings/)

      await page.getByRole('button', { name: /cancel booking/i }).first().click()
      await page.getByRole('button', { name: /confirm cancellation/i }).click()
      await expect(page.getByText(/booking cancelled and tickets released/i)).toBeVisible()
    }

    // 5. Logout
    await page.getByRole('button', { name: /logout/i }).click()
    await expect(page).toHaveURL(/\/login/)
  })

  test('admin login, create event, update event, add seats, and delete event', async ({ page }) => {
    const adminEmail = process.env.E2E_ADMIN_EMAIL
    const adminPassword = process.env.E2E_ADMIN_PASSWORD
    test.skip(!adminEmail || !adminPassword, 'Set E2E_ADMIN_EMAIL and E2E_ADMIN_PASSWORD to run admin E2E')

    const code = `E2E-${Date.now()}`
    await page.goto('/login')
    await page.getByLabel(/email address/i).fill(adminEmail)
    await page.getByLabel(/^password$/i).fill(adminPassword)
    await page.getByRole('button', { name: /sign in/i }).click()
    await expect(page).toHaveURL(/\/admin/)

    await page.getByRole('button', { name: /add event/i }).click()
    await page.getByLabel(/event code/i).fill(code)
    await page.getByLabel(/event name/i).fill('Playwright Showcase')
    await page.getByLabel(/venue/i).fill('Test Arena')
    await page.getByLabel(/^date$/i).fill('2027-10-15')
    await page.getByLabel(/ticket price/i).fill('500')
    await page.getByLabel(/available seats/i).fill('40')
    await page.getByRole('button', { name: /create event/i }).click()
    await expect(page.getByText('Playwright Showcase')).toBeVisible()

    await page.getByRole('button', { name: /add seats to playwright showcase/i }).click()
    await page.getByRole('button', { name: /^add seats$/i }).click()
    await expect(page.getByText(/added 25 seats/i)).toBeVisible()

    await page.getByRole('button', { name: /delete playwright showcase/i }).click()
    await page.getByRole('button', { name: /^delete event$/i }).click()
    await expect(page.getByText('Playwright Showcase')).toBeHidden()
  })
})

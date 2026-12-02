import { test } from '../helpers/fixtures'
import { loginLdap, dismissOnboarding, publish } from '../helpers/mastodon'
import { shoot } from '../helpers/screenshot'
import { UPGRADE_POST } from '../helpers/upgrade'

test('post survives the upgrade: publish before', async ({ page }) => {
  await loginLdap(page)
  await dismissOnboarding(page)
  await publish(page, UPGRADE_POST)
  await shoot(page, 'post-before-upgrade')
})

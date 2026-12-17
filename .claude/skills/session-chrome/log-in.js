// Readies a login page for one account, its password filled by Chrome alone. Returns no password, and presses nothing.
async (page) => {
  // No session reaches Chrome's own list of accounts, so a page filled for another account is left as it is.
  const account = 'ACCOUNT';
  const user = page.locator('input:is([type=email], [type=text]):visible').first();
  const pass = page.locator('input[type=password]:visible').first();
  const asksPass = await pass.count() > 0;
  const filled = async () => asksPass && await pass.evaluate(p => p.matches(':autofill'));
  if (await user.count()) {
    // A page reads what Chrome filled only after a click.
    await user.click();
    await page.waitForTimeout(800);
    const held = await user.inputValue();
    if (held !== account && await filled()) return `Blocked: Chrome filled ${held || 'another account'}.`;
    // fill replaces the whole field. Typing would add to what it holds.
    if (held !== account) await user.fill(account);
    if (await user.inputValue() !== account) return 'Blocked: the email field does not read the account.';
    if (!asksPass) return 'Email ready: press on, then run this again.';
  }
  if (!asksPass) return 'Blocked: no login field on this page.';
  return await filled() ? 'Ready: press the login button.' : 'Blocked: Chrome filled no password.';
}

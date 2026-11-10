import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { test } from 'node:test';
import { runInNewContext } from 'node:vm';

const require = createRequire(import.meta.url);
const { createProfileIssueUrl } = require('../public/js/profile-issue-url.js');

test('classic browser scripts can use the shared profile URL helper', () => {
  const source = readFileSync(new URL('../public/js/profile-issue-url.js', import.meta.url), 'utf8');
  const browser = { URLSearchParams };
  runInNewContext(source, browser);
  assert.equal(browser.OSSHProfileIssue.createProfileIssueUrl(), createProfileIssueUrl());
});

test('Community profile button uses a prefilled forge issue URL', () => {
  const communityPage = readFileSync(new URL('../public/community.html', import.meta.url), 'utf8');
  assert.match(communityPage, /<script src="js\/profile-issue-url\.js"><\/script>/);
  assert.match(communityPage, /window\.open\(OSSHProfileIssue\.createProfileIssueUrl\(\)/);
  assert.doesNotMatch(communityPage, /github\.com\/[^\s"`]*\/issues\/new/);

  const url = new URL(createProfileIssueUrl());
  assert.equal(url.origin, 'https://git.owaspblt.org');
  assert.equal(url.pathname, '/BLT/issues/new');
  assert.equal(url.searchParams.get('template'), 'user_profile.yml');
  assert.equal(url.searchParams.get('title'), '[PROFILE] Community Profile');
  assert.equal(url.searchParams.get('labels'), 'profile');
});

test('Analyzed profiles retain their prefilled fields', () => {
  const url = new URL(createProfileIssueUrl({
    title: '[PROFILE] Ada Lovelace',
    github_username: 'ada',
    body: 'Analysis summary',
  }));
  assert.equal(url.searchParams.get('title'), '[PROFILE] Ada Lovelace');
  assert.equal(url.searchParams.get('github_username'), 'ada');
  assert.equal(url.searchParams.get('body'), 'Analysis summary');
  assert.equal(url.searchParams.get('labels'), 'profile');
});

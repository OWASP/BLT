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

test('the analyzed-profile page loads the URL helper before app.js', () => {
  const indexPage = readFileSync(new URL('../public/index.html', import.meta.url), 'utf8');
  const helperScript = '<script src="js/profile-issue-url.js"></script>';
  const appScript = '<script src="js/app.js"></script>';
  assert.ok(indexPage.includes(helperScript));
  assert.ok(indexPage.indexOf(appScript) > indexPage.indexOf(helperScript));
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

test('analyzed profiles preserve their fields and special characters', () => {
  const browser = {
    URLSearchParams,
    document: {
      getElementById(id) {
        if (id === 'ossh-form') return { addEventListener() {} };
        if (id === 'footer-year') return { textContent: '' };
        return null;
      },
      addEventListener() {},
    },
  };
  runInNewContext(readFileSync(new URL('../public/js/profile-issue-url.js', import.meta.url), 'utf8'), browser);
  runInNewContext(readFileSync(new URL('../public/js/app.js', import.meta.url), 'utf8'), browser);

  const name = 'Ada & Bob #1 + C++';
  const bio = 'C++ & JavaScript #1';
  const url = new URL(browser.buildProfileIssueUrl({
    github_stats: {
      username: 'ada', name, bio, languages: ['C++', 'C#'],
      public_repos: 1, followers: 2, following: 3,
    },
    recommended_repos: [],
    recommended_communities: [],
    recommended_articles: [],
    recommended_discussion_channels: [],
  }));
  assert.equal(url.origin, 'https://git.owaspblt.org');
  assert.equal(url.pathname, '/BLT/issues/new');
  assert.equal(url.hash, '');
  assert.equal(url.searchParams.get('template'), 'user_profile.yml');
  assert.equal(url.searchParams.get('title'), `[PROFILE] ${name}`);
  assert.equal(url.searchParams.get('labels'), 'profile');
  assert.equal(url.searchParams.get('github_username'), 'ada');
  assert.equal(url.searchParams.get('display_name'), name);
  assert.equal(url.searchParams.get('bio'), bio);
  assert.equal(url.searchParams.get('skills'), 'C++, C#');
  assert.match(url.searchParams.get('body'), /Ada & Bob #1 \+ C\+\+/);
});

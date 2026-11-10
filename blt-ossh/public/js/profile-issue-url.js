(function (root) {
  const issueUrl = 'https://git.owaspblt.org/BLT/issues/new';

  function createProfileIssueUrl(fields = {}) {
    const params = new URLSearchParams({
      template: 'user_profile.yml',
      title: '[PROFILE] Community Profile',
      labels: 'profile',
      ...fields,
    });
    return `${issueUrl}?${params.toString()}`;
  }

  const api = { createProfileIssueUrl };
  if (typeof module === 'object' && module.exports) module.exports = api;
  root.OSSHProfileIssue = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);

var OSSHProfileIssue = {
  createProfileIssueUrl(fields = {}) {
    const params = new URLSearchParams({
      template: 'user_profile.yml',
      title: '[PROFILE] Community Profile',
      labels: 'profile',
      ...fields,
    });
    return `https://git.owaspblt.org/BLT/issues/new?${params.toString()}`;
  },
};

if (typeof module === 'object' && module.exports) {
  module.exports = OSSHProfileIssue;
}

# BACON Public Assets & Documentation

This directory contains static HTML documentation pages and assets for the BACON (Blockchain Assisted Contribution Network) project, served directly via Cloudflare Workers.

## 🌐 Live Site

Visit the site at: https://rewards.owaspblt.org

## 📚 Documentation Pages

The site includes comprehensive documentation for integrating the BACON ecosystem:

- **Homepage** (`index.html`) - Overview and features
- **Getting Started** (`getting-started.html`) - Quick start guide
- **API Reference** (`api-reference.html`) - Complete SDK documentation
- **Bitcoin Integration** (`bitcoin-integration.html`) - Bitcoin/Runes protocol guide
- **Solana Integration** (`solana-integration.html`) - Solana/SPL token guide
- **GitHub Actions** (`github-actions.html`) - CI/CD automation guide
- **Security** (`security.html`) - Security best practices

## 🎨 Customization

### Styling

Pages use Tailwind CSS via CDN along with `static/blt-theme.css`:

- Tailwind utility classes for layout, typography, and responsive design
- Custom styles and theme definitions in `static/blt-theme.css`
- Responsive design with mobile-first approach

### Content

All HTML files use semantic markup and can be edited directly. The site uses:

- Tailwind CSS & BLT theme stylesheet
- Mobile-responsive layout
- SEO-optimized markup

## 🚀 Local Development

To preview the pages locally:

```bash
# Option 1: Preview via Wrangler (recommended)
cd blt-rewards
npx wrangler dev

# Option 2: Serve static files directly with Python
python -m http.server 8000 -d blt-rewards/public
```

## 📦 Static Assets

- `static/blt-theme.css` - Custom BLT theme stylesheet
- `static/images/` - Image assets (`blt-rewards-logo.svg`, `logo.png`)

## 📝 Adding New Pages

1. Create a new HTML file in the `public/` directory
2. Copy header navigation and footer from an existing page
3. Add your content in the `<main>` section
4. Update navigation links across all relevant pages

## 🤝 Contributing

Contributions to improve the documentation are welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test locally (`cd blt-rewards && npx wrangler dev`)
5. Submit a pull request

## 📄 License

This documentation is part of the OWASP BLT Project and is licensed under the GNU AGPL-3.0, like the rest of BLT-Rewards (see [LICENSE](../LICENSE)).

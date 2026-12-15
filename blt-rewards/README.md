# 🥓 BLT-Rewards (BACON)

**Live Site:** [https://rewards.owaspblt.org/](https://rewards.owaspblt.org/)<br>
**Source Code:** [https://git.owaspblt.org/BLT/BLT-Rewards](https://git.owaspblt.org/BLT/BLT-Rewards)

**Blockchain Assisted Contribution Network**

Incentivize Open Source Contributions with Bitcoin & Solana Rewards

## 🚀 Overview

BACON is a cutting-edge blockchain-based token system designed to incentivize engagement and contributions within open-source ecosystems. By integrating with Bitcoin (via Runes protocol) and Solana blockchains, BACON introduces a transparent, secure, and gamified environment that rewards developers and contributors for their efforts.

## 📋 Project Structure

This is a Cloudflare Worker-based application with the following structure:

```
blt-rewards/
├── .env.example              # Root environment variables template
├── .gitignore
├── bacon-etch.yaml           # Runes etching configuration
├── bacon.png                 # BACON artwork
├── BLT BTC Runes documentation .md # Runes documentation
├── CONTRIBUTING.md           # Contribution guidelines
├── LICENSE                   # License file
├── logo.png                  # BACON logo
├── logo.svg                  # BACON SVG logo
├── package.json              # Node.js dependencies
├── README.md                 # Project readme
├── setup-mainnet.sh          # Mainnet node setup script
├── setup-ord.sh              # Ord server setup script
├── setup_bacon_node.sh       # Setup script for BACON node
├── wrangler.toml             # Cloudflare Worker configuration
├── mainnet-1-ip-131/         # Mainnet Bitcoin configuration
│   ├── bitcoin.conf
│   └── bitcoind.service
├── ord-server/               # Bitcoin Ordinals/Runes server
│   ├── .env.example
│   ├── .gitignore
│   ├── example-split.yaml
│   ├── ord-api.py
│   ├── ord-flask.service
│   └── requirements.txt
├── public/                   # Static HTML pages and assets
│   ├── README.md             # Public documentation readme
│   ├── api-reference.html    # API documentation
│   ├── bitcoin-integration.html # Bitcoin integration guide
│   ├── getting-started.html  # Getting started guide
│   ├── github-actions.html   # GitHub Actions guide
│   ├── index.html            # Main landing page
│   ├── security.html         # Security documentation
│   ├── solana-integration.html  # Solana integration guide
│   └── static/               # Static assets
│       ├── blt-theme.css     # BLT theme stylesheet
│       └── images/           # Image assets
│           ├── blt-rewards-logo.svg
│           └── logo.png
├── regtest/                  # Bitcoin regtest configuration
│   ├── bitcoin.conf
│   └── regtest.service
├── sol-bacon/                # Solana BACON SPL token assets and setup
│   ├── bacon-sol.jpeg
│   ├── metadata.json
│   └── setup-solana-bacon.sh
├── src/                      # Python worker source code
│   └── index.py              # Main Cloudflare Worker entry point
└── tests/                    # Test suite
    ├── conftest.py
    └── test_index.py
```

## 🛠️ Development

### Prerequisites

- Node.js (v18 or higher)
- npm or yarn
- Cloudflare account
- Wrangler CLI

### Architecture Notes

This project uses **Cloudflare Workers with Python runtime** for dynamic API endpoints and **Cloudflare's built-in asset serving** for static files:

- **Static Assets**: All files in `public/` are automatically served by Cloudflare's asset handling (configured in `wrangler.toml`)
- **Python Worker**: Handles API routes and redirects - does NOT use file I/O operations
- **No File Reading**: Cloudflare Workers runtime doesn't support traditional file operations like `open()`. Static files are served directly by Cloudflare.

### Setup

1. Clone the repository:
```bash
git clone https://git.owaspblt.org/BLT.git
cd BLT/blt-rewards
```

2. Install dependencies:
```bash
npm install
```

3. Copy environment variables:
```bash
cp .env.example .env
# Edit .env with your configuration
```

4. Start development server:
```bash
npm run dev
```

### Available Scripts

- `npm run dev` - Start development server
- `npm run deploy` - Deploy to production
- `npm run deploy:dev` - Deploy to development environment

## 🌐 Deployment

Deploy to Cloudflare Workers:

```bash
npm run deploy
```

For development environment:
```bash
npm run deploy:dev
```

## ✨ Features

- ✨ Multi-Chain Support (Bitcoin & Solana)
- 🔒 Secure & Transparent
- 🎮 Gamification
- 🤖 GitHub Actions Integration
- ⚡ Serverless Architecture (Cloudflare Workers)

## 📚 Documentation

The documentation is available as static HTML pages in the `public/` directory:

- [**Getting Started**](public/getting-started.html) - Installation and setup guide
- [**Bitcoin Integration**](public/bitcoin-integration.html) - Bitcoin & Runes protocol integration
- [**Solana Integration**](public/solana-integration.html) - Solana blockchain integration
- [**GitHub Actions**](public/github-actions.html) - CI/CD automation setup
- [**API Reference**](public/api-reference.html) - Complete API documentation
- [**Security**](public/security.html) - Security best practices and considerations

Visit the [main documentation site](public/index.html) for a complete overview.

## 🔐 Security

For security concerns and best practices, please refer to our [Security Documentation](public/security.html) or contact the OWASP BLT team.

**Important:** Never commit private keys or sensitive credentials to the repository. Use environment variables and GitHub Secrets for sensitive data.

## 📄 License

This project is licensed under the terms specified in the LICENSE file.

## 🤝 Contributing

Contributions are welcome! Please read our [**CONTRIBUTING.md**](CONTRIBUTING.md) for the full local setup guide, environment variable instructions, branching conventions, and PR guidelines before getting started.

## 🔗 Links

- [OWASP BLT Project](https://git.owaspblt.org/BLT)
- [BLT Main Repository](https://git.owaspblt.org/BLT/BLT-Core)
- [Documentation Site](public/index.html)
- [GitHub Repository](https://git.owaspblt.org/BLT/BLT-Rewards)

---

Made with ❤️ by the OWASP BLT Team

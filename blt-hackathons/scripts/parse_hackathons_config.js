#!/usr/bin/env node

const fs = require('fs');
const { parseConfig } = require('./config-source.cjs');

const sourcePath = process.argv[2] || 'public/js/hackathons-config.js';
const outputPath = process.argv[3] || '/tmp/hackathons-config-parsed.json';
const source = fs.readFileSync(sourcePath, 'utf8');
const config = parseConfig(source);

config.hackathons.forEach(hackathon => {
    if (hackathon.github) hackathon.github.token = '';
    if (hackathon.gitlab) hackathon.gitlab.token = '';
});

fs.writeFileSync(outputPath, JSON.stringify(config));
console.log(`Parsed ${config.hackathons.length} hackathon(s) to ${outputPath}`);

/**
 * Multiple Hackathons Configuration
 * 
 * This file contains configuration for multiple hackathons.
 * Each hackathon has a unique slug used in the URL.
 */

// Every project folder of the BLT monorepo on git.owaspblt.org (scripts/routing/projects.tsv;
// test/test_forkmesh.py checks that the two lists match). gitlab.com/owasp-blt is closed; the
// 57 GitLab projects these replace map one to one (owasp-blt/blt is blt-legacy, formerly blt-core).
const OWASP_BLT_PROJECT_FOLDERS = [
    "blt-action",
    "blt-api",
    "blt-autopatch",
    "blt-blog",
    "blt-byte",
    "blt-cli",
    "blt-cron",
    "blt-cve",
    "blt-dash",
    "blt-design",
    "blt-design-contest",
    "blt-docs",
    "blt-enforcement",
    "blt-extension",
    "blt-flutter",
    "blt-gitcaster",
    "blt-gsoc",
    "blt-hackathons",
    "blt-hackerhouse",
    "blt-home",
    "blt-ideas",
    "blt-jobs",
    "blt-ketchup",
    "blt-leaf",
    "blt-legacy",
    "blt-lettuce",
    "blt-mayo",
    "blt-mcp",
    "blt-monitor",
    "blt-netguardian",
    "blt-netguardian-client",
    "blt-newsletter",
    "blt-next",
    "blt-nexus",
    "blt-ossh",
    "blt-owasp-bumper",
    "blt-owasp-metadata",
    "blt-owasp-projects",
    "blt-owasp-wich",
    "blt-pages",
    "blt-panini",
    "blt-pool",
    "blt-preflight",
    "blt-profiles",
    "blt-rewards",
    "blt-safecloak",
    "blt-sammich",
    "blt-sizzle",
    "blt-start",
    "blt-timer",
    "blt-toasty",
    "blt-tomato",
    "blt-university",
    "blt-vanish",
    "blt-waypoint",
    "blt-zero",
    "coderabbit",
    "my-gsoc-tool",
];

const HACKATHONS_CONFIG = {
    // List of all hackathons
    hackathons: [
        {
            // Unique identifier for URL (no spaces, lowercase recommended)
            slug: "blt-mentor-warmup",

            // Basic Information
            name: "BLT Mentor Warmup Hackathon",
            description: `BLT Mentor Warmup - A dedicated hackathon for OWASP BLT mentors to lead by example and contribute to the organization's projects. To register, please add yourself to the mentor pool and then do a PR to this repo with your GitHub username — you can then submit PRs to all of the repos in the org.`,
            organizer: "OWASP BLT",

            // Optional rules section
            rules: `
                1. All pull requests must be submitted during the hackathon period (Oct 31, 2025 - Mar 30, 2026)
                2. PRs must be merged to count towards the leaderboard
                3. All repositories in the BLT organization are eligible
                4. Be respectful and follow each project's contribution guidelines
                5. Have fun and lead by example!
            `,

            // Hackathon Timeline (ISO 8601 format)
            startTime: "2025-10-31T00:00:00Z",
            endTime: "2026-03-30T18:00:00Z",

            // GitHub Configuration
            github: {
                token: "",

                // Organization field - all repos in this org will be tracked
                organization: "OWASP-BLT",
                // Fallback repositories in case organization fetch fails
                repositories: [
                    "OWASP-BLT/BLT",
                    "OWASP-BLT/BLT-Extension",
                    "OWASP-BLT/BLT-Rewards",
                    "OWASP-BLT/BLT-Action",
                    "OWASP-BLT/BLT-Flutter",
                    "OWASP-BLT/BLT-Lettuce",
                    "OWASP-BLT/BLT-Raven"
                ]
            },

            // Prizes Configuration
            prizes: [],

            // Sponsors Configuration (optional)
            sponsors: [],

            // Display Options
            display: {
                showRepoStats: true,
                maxLeaderboardEntries: Infinity,
                showPRsInLeaderboard: true,
                showReviewsInLeaderboard: true
            },

            // Optional: path to a YAML file listing allowed participants.
            // When set, only the listed GitHub usernames are counted as
            // contributors (merged PRs leaderboard) AND reviewers
            // (review leaderboard).
            participantsFile: "hackathon-participants/blt-mentor-warmup.yml",

            // Banner image (optional)
            bannerImage: "images/blt-mentor-warmup.webp"
        },
        {
            // Unique identifier for URL (no spaces, lowercase recommended)
            slug: "gsoc-2026-warmup",
            
            // Basic Information
            name: "GSOC 2026 Warmup",
            description: `GSOC 2026 Warmup - Preparation event for Google Summer of Code contributors in the OWASP BLT organization.`,
            organizer: "OWASP BLT",
            
            // Optional rules section
            rules: `
                1. All pull requests must be submitted during the hackathon period (Nov 01, 2025 - May 09, 2026)
                2. PRs must be merged to count towards the leaderboard
                3. All repositories in the BLT organization are eligible
                4. Be respectful and follow each project's contribution guidelines
                5. Have fun and learn something new!
            `,
            
            // Hackathon Timeline (ISO 8601 format)
            startTime: "2025-11-01T00:00:00Z",
            endTime: "2026-05-09T23:59:59Z",
            
            // GitHub Configuration
            github: {
                // Your GitHub personal access token (optional, but recommended to avoid rate limits)
                token: "",
                
                // Organization field - all repos in this org will be tracked
                organization: "OWASP-BLT",
                // Fallback repositories in case organization fetch fails
                repositories: [
                    "OWASP-BLT/BLT",
                    "OWASP-BLT/BLT-Extension",
                    "OWASP-BLT/BLT-Rewards",
                    "OWASP-BLT/BLT-Action",
                    "OWASP-BLT/BLT-Flutter",
                    "OWASP-BLT/BLT-Lettuce",
                    "OWASP-BLT/BLT-Raven"
                ]
            },
            
            // Prizes Configuration
            prizes: [],
            
            // Sponsors Configuration (optional)
            sponsors: [],
            
            // Display Options
            display: {
                showRepoStats: true,
                maxLeaderboardEntries: Infinity,
                showPRsInLeaderboard: true,
                showReviewsInLeaderboard: true
            },
            
            // Banner image (optional)
            bannerImage: "images/gsoc-2026-warmup.webp"
        },
        {
            slug: "top-50-2027-s1",
            name: "BLT Top 50 · Season 1",
            description: `The 50 contributors who did the most for OWASP BLT from January to March 2027. Points come from merged pull requests, reviews and issues across every BLT project. Work on the GSOC 2027 Warmup counts here too.`,
            organizer: "OWASP BLT",
            rules: `
                Points
                • Merged pull request: 10. Changes of fewer than 10 lines outside docs and lockfiles: 1.
                • Review with written feedback on someone else's pull request: 4.
                • Issue accepted by triage: 2, up to 3 a day. Closing an accepted issue: 3.
                • Opening pull requests or issues, commits and comments: 0.

                Limits
                • At most 3 merged pull requests a day and 20 a month count.
                • Merge points are pending for 14 days. A pull request reverted in that time earns nothing.
                • The first two contributors to review a pull request earn points, and reviewing the same person counts once a week.
                • Pull requests must fill in the AI model field and follow the AI Policy.

                The list
                • Maintainers are listed separately, so all 50 places go to contributors. Bots don't count.
                • One account per person.
                • Activity from January 1 to March 31, 2027 (UTC) counts. The list is final on April 15, after maintainers review it. Any removal is shown with its reason.
            `,
            startTime: "2027-01-01T00:00:00Z",
            endTime: "2027-03-31T23:59:59Z",
            provider: "forkmesh",
            forkmesh: {
                url: "https://git.owaspblt.org",
                owner: "owasp-blt",
                repo: "BLT",
                webUrl: "https://git.owaspblt.org/BLT",
                paths: OWASP_BLT_PROJECT_FOLDERS   // for the totals and project list; points cover the whole repository
            },

            // Ranked by points (season_score.py; rules in docs/top-50-plan.md). Point values come from
            // the forge's Activity weights; the caps default to the values in the rules above.
            season: {
                size: 50,
                finalAt: "2027-04-15T12:00:00Z",   // refreshes go on until then: the last merges need 14 days
                maintainers: ["donnieblt"],
                aliases: {},          // { "second-account": "main-account" }
                fullPointPulls: [],   // small pulls that deserve full points, such as a security fix
                excludePulls: {},     // { 123: "reason" }
                excludePeople: {}     // { "username": "short public reason" }
            },

            prizes: [
                { position: 1, title: "All 50", value: "Certificate and profile badge", description: "For everyone on the final list." },
                { position: 2, title: "Top 10", value: "Named in the announcement", description: "In #project-blt when the list is final." }
            ],
            sponsors: [],
            display: {
                showRepoStats: true,
                maxLeaderboardEntries: Infinity,
                showPRsInLeaderboard: true,
                showReviewsInLeaderboard: true
            },

            bannerImage: "images/top-50-2027-s1.webp"
        },
        {
            // Unique identifier for URL (no spaces, lowercase recommended)
            slug: "gsoc-2027-warmup",

            // Basic Information
            name: "GSOC 2027 Warmup",
            description: `GSOC 2027 Warmup - Preparation event for Google Summer of Code contributors to the OWASP BLT projects on git.owaspblt.org.`,
            organizer: "OWASP BLT",

            // Optional rules section
            rules: `
                1. All pull requests must be submitted during the hackathon period (Oct 31, 2026 - May 09, 2027)
                2. Pull requests must be merged to count towards the leaderboard
                3. All projects in the BLT repository on git.owaspblt.org are eligible
                4. Be respectful and follow each project's contribution guidelines
                5. Have fun and learn something new!
            `,

            // Hackathon Timeline (ISO 8601 format)
            startTime: "2026-10-31T00:00:00Z",
            endTime: "2027-05-09T23:59:59Z",

            // Source: the BLT monorepo on git.owaspblt.org, one folder per project.
            // Pull requests and issues count for the project folders they touch or are
            // labelled for (see fetch_stats.py / forkmesh_source.py).
            provider: "forkmesh",
            forkmesh: {
                url: "https://git.owaspblt.org",
                owner: "owasp-blt",
                repo: "BLT",
                webUrl: "https://git.owaspblt.org/BLT",
                paths: OWASP_BLT_PROJECT_FOLDERS
            },

            // Slack messages per participant in the OWASP and BLT workspaces during the event.
            // With a bot token participants are matched to Slack automatically; slackUsersFile
            // overrides a match (see README.md, "Slack activity").
            trackSlack: true,
            slackUsersFile: "hackathon-participants/gsoc-2027-warmup-slack.yml",

            // Prizes Configuration
            prizes: [],

            // Sponsors Configuration (optional)
            sponsors: [],

            // Display Options
            display: {
                showRepoStats: true,
                maxLeaderboardEntries: Infinity,
                showPRsInLeaderboard: true,
                showReviewsInLeaderboard: true
            },

            bannerImage: "images/gsoc-2027-warmup.webp"
        },
        {
            slug: "may-2025-hackathon",
            name: "May Hackathon $100 prize",
            description: `This hackathon will focus on only issues with the $5 bounty on them. The prize is $100 to the person with the most merged PRs within the time period.`,
            organizer: "OWASP BLT",
            rules: `
                1. All pull requests must be submitted during the hackathon period (May 11, 2025 - June 1, 2025)
                2. PRs must be merged to count towards the leaderboard
                3. Only issues with the $5 bounty label are eligible
                4. Be respectful and follow each project's contribution guidelines
                5. Have fun and learn something new!
            `,
            startTime: "2025-05-11T00:00:00Z",
            endTime: "2025-06-01T23:59:59Z",
            github: {
                token: "",
                // Organization field - all repos in this org will be tracked
                organization: "OWASP-BLT",
                // Fallback repositories in case organization fetch fails
                repositories: [
                    "OWASP-BLT/BLT",
                    "OWASP-BLT/BLT-Extension",
                    "OWASP-BLT/BLT-Rewards",
                    "OWASP-BLT/BLT-Action",
                    "OWASP-BLT/BLT-Flutter",
                    "OWASP-BLT/BLT-Lettuce",
                    "OWASP-BLT/BLT-Raven"
                ]
            },
            prizes: [
                {
                    position: 1,
                    title: "First Place",
                    description: "Most merged pull requests",
                    value: "$100"
                }
            ],
            sponsors: [],
            display: {
                showRepoStats: true,
                maxLeaderboardEntries: Infinity,
                showPRsInLeaderboard: true,
                showReviewsInLeaderboard: true
            },
            
            // Banner image (optional)
            bannerImage: "images/may-2025-hackathon.webp",

            // Number of contributors (optional)
            contributors: 12
        },
        {
            slug: "summer-2025-hackathon",
            name: "OWASP BLT Summer 2025 hackathon $200 prize",
            description: `This leaderboard is for new PRs from Feb 28 to May 8, the prize will be paid by DonnieBLT by BCH (preferred) or Github Sponsors`,
            organizer: "OWASP BLT",
            rules: `
                1. All pull requests must be submitted during the hackathon period (Feb 28, 2025 - May 08, 2025)
                2. PRs must be merged to count towards the leaderboard
                3. All repositories in the BLT organization are eligible
                4. Be respectful and follow each project's contribution guidelines
                5. Prize paid by DonnieBLT via BCH (preferred) or Github Sponsors
            `,
            startTime: "2025-02-28T00:00:00Z",
            endTime: "2025-05-08T23:59:59Z",
            github: {
                token: "",
                // Organization field - all repos in this org will be tracked
                organization: "OWASP-BLT",
                // Fallback repositories in case organization fetch fails
                repositories: [
                    "OWASP-BLT/BLT",
                    "OWASP-BLT/BLT-Extension",
                    "OWASP-BLT/BLT-Rewards",
                    "OWASP-BLT/BLT-Action",
                    "OWASP-BLT/BLT-Flutter",
                    "OWASP-BLT/BLT-Lettuce",
                    "OWASP-BLT/BLT-Raven"
                ]
            },
            prizes: [
                {
                    position: 1,
                    title: "First Place",
                    description: "Most merged pull requests",
                    value: "$200"
                }
            ],
            sponsors: [],
            display: {
                showRepoStats: true,
                maxLeaderboardEntries: Infinity,
                showPRsInLeaderboard: true,
                showReviewsInLeaderboard: true
            },
            
            // Banner image (optional)
            bannerImage: "images/b43f3d7d-5626-4678-bf0f-a149d8938f84 (1).webp",

            // Number of contributors (optional)
            contributors: 15
        }
    ],
    
    // Global settings
    global: {
        siteName: "BLT Hackathons",
        siteDescription: "Open source hackathon platform",
        organizationName: "OWASP BLT",
        organizationUrl: "https://git.owaspblt.org/BLT"
    }
};

/**
 * Helper function to get hackathon by slug
 */
function getHackathonBySlug(slug) {
    return HACKATHONS_CONFIG.hackathons.find(h => h.slug === slug);
}

/**
 * Helper function to get all hackathons
 */
function getAllHackathons() {
    return HACKATHONS_CONFIG.hackathons;
}

# Images Directory

Place your hackathon banner images, sponsor logos, and other graphics in this directory.

## Hackathon Banners

Give every event its own image, named after its slug (`images/<slug>.webp`). A test fails when an
event has no image, shares one, or names a missing file.

## Recommended Sizes

- **Banner Image**: 1600x800px (2:1). Cards crop a little off the top and bottom and put the status
  badge in the top right corner, so keep text away from those edges.
- **Sponsor Logos**: 200x200px (square, transparent background recommended)

## Example Usage

```javascript
// In hackathons-config.js
{
    slug: "my-hackathon",
    name: "My Hackathon",
    // ... other config
    bannerImage: "images/my-hackathon-banner.png"
}
```

The banner will be displayed:
- On the hackathon dashboard page as a background image
- On the index page in the hackathon card

## Note

If banner images are not available, the system will fall back to a gradient background.

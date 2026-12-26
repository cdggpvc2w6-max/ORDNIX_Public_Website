/* ordnix.ca settings - the ONLY file you need to edit for links, sale banner, and measurement.
   After editing, commit and push; GitHub Pages republishes in a minute or two. */
window.ORDNIX_CONFIG = {
  steamAppId: 5121840,
  steamUrl: "https://store.steampowered.com/app/5121840/ORDNIX/",
  steamCommunityUrl: "https://steamcommunity.com/app/5121840/discussions/",
  steamNewsUrl: "https://store.steampowered.com/news/app/5121840/",

  // Active seasonal sale ribbon. Flip active to false when the sale ends to hide the ribbon
  // and switch CTA buttons back to "Play on Steam".
  saleBanner: {
    active: true,
    badge: "WINTER SALE · 75% OFF",
    badgeShort: "75% OFF",
    text: "Save 75% on Steam Early Access through Jan 4 — Build 6.6.11 live on Windows & Native Linux",
    cta: "Get on Steam · $6.24",
    heroCta: "Deploy on Steam · $6.24",
    regularPrice: "$24.99",
    salePrice: "$6.24",
    endIso: "2027-01-04T18:00:00Z"
  },

  // Official community links (set to "" to hide any link).
  redditUrl: "https://www.reddit.com/user/ORDNIX/",
  discordUrl: "https://discord.gg/duUnnQDG7",

  // Reddit Pixel ID from Reddit Ads > Events Manager (looks like "a2_xxxxxxxxxxxx"). Leave "" and NO tracker
  // loads at all. When set, visitors are asked first; the pixel loads only if they choose Allow.
  redditPixelId: "",

  // Optional public contact address for the Support page. Leave "" to send players to the Steam discussions
  // (the support channel the game's EULA names).
  supportEmail: "",

  // Public press / creator review-key contact shown on /press/#creators.
  pressEmail: "canadiandemiray@gmail.com",

  // First-party self-hosted telemetry endpoint (DigitalOcean VM behind Caddy HTTPS).
  // Set to "" to disable beacons entirely. Visit ?ordnix_ignore=1 once to exclude your browser.
  telemetryUrl: "https://t.ordnix.ca/e",

  // UTM tags added to every Steam button on the site (Steamworks > Marketing & Visibility > UTM Analytics).
  // Visitors who arrive with their own utm_* tags (e.g. from a Reddit ad) keep those instead.
  siteUtm: { utm_source: "ordnix_site", utm_medium: "website", utm_campaign: "site_b6611" }
};

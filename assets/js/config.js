/* ordnix.ca settings - the ONLY file you need to edit for links and measurement.
   After editing, commit and push; GitHub Pages republishes in a minute or two. */
window.ORDNIX_CONFIG = {
  steamAppId: 5121840,
  steamUrl: "https://store.steampowered.com/app/5121840/ORDNIX/",
  steamCommunityUrl: "https://steamcommunity.com/app/5121840/discussions/",

  // Your Reddit brand profile once it exists, e.g. "https://www.reddit.com/user/ORDNIX_game/" (or a subreddit,
  // "https://www.reddit.com/r/ORDNIX/"). While this is "", every Reddit link on the site stays hidden.
  redditUrl: "",

  // Reddit Pixel ID from Reddit Ads > Events Manager (looks like "a2_xxxxxxxxxxxx"). Leave "" and NO tracker
  // loads at all. When set, visitors are asked first; the pixel loads only if they choose Allow.
  redditPixelId: "",

  // Optional public contact address for the Support page. Leave "" to send players to the Steam discussions
  // (the support channel the game's EULA names).
  supportEmail: "",

  // UTM tags added to every Steam button on the site (Steamworks > Marketing & Visibility > UTM Analytics).
  // Visitors who arrive with their own utm_* tags (e.g. from a Reddit ad) keep those instead.
  siteUtm: { utm_source: "ordnix_site", utm_medium: "website", utm_campaign: "site" }
};

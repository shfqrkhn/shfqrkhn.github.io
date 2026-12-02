/* Hand-written Defend directory. Links open only when the user pastes them elsewhere; the app does not fetch. */
(function (g) {
  "use strict";
  g.IntelInsightDefendCatalog = [
    {
      id: "ca-drop",
      category: "official",
      title: "California Delete Request and Opt-out Platform",
      summary:
        "California residents can ask registered data brokers to delete personal information through the state portal. Sign in with a free account the state operates.",
      steps: [
        "Confirm you live in California or qualify under state rules.",
        "Open the portal URL in a browser you trust.",
        "Follow the portal prompts to submit delete or opt-out requests.",
        "Save confirmation numbers in this app's notes below."
      ],
      url: "https://privacy.ca.gov/drop",
      lastChecked: "2026-11-18"
    },
    {
      id: "google-personal-info",
      category: "search",
      title: "Google results with your contact details",
      summary:
        "Google may remove certain personal contact or ID info from search when you ask and when their policy covers the result.",
      steps: [
        "Open the removal request page.",
        "Pick the result type that matches what you found.",
        "Submit the form with the exact URL and your role (subject or authorized agent).",
        "Track the case ID in your notes."
      ],
      url: "https://support.google.com/websearch/answer/9673730",
      lastChecked: "2026-11-20"
    },
    {
      id: "bing-content-removal",
      category: "search",
      title: "Microsoft Bing sensitive content removal",
      summary:
        "Bing offers a form to report pages that expose personal data or violate their content policies.",
      steps: [
        "Open the Bing content removal form.",
        "Choose the scenario that fits the listing.",
        "Provide the URL and a short factual description.",
        "Record the reference number if one is shown."
      ],
      url: "https://www.microsoft.com/en-us/bing/bing-privacy/delete",
      lastChecked: "2026-11-20"
    },
    {
      id: "spokeo-optout",
      category: "broker",
      title: "Spokeo profile suppression",
      summary:
        "Spokeo lists people-search entries and publishes an opt-out path on their site. Use your real details only on their form, not in this app.",
      steps: [
        "Search for your listing in a browser you control.",
        "Open Spokeo's opt-out page from their footer or help center.",
        "Submit the form and complete any email verification they send.",
        "Mark status here after you verify the listing changed."
      ],
      url: "https://www.spokeo.com/optout",
      lastChecked: "2026-11-15"
    },
    {
      id: "whitepages-suppress",
      category: "broker",
      title: "Whitepages listing suppression",
      summary:
        "Whitepages offers a suppression request for residential listings shown in their directory product.",
      steps: [
        "Find your listing on whitepages.com.",
        "Use their suppression or privacy link for that listing.",
        "Complete identity checks they require on their site.",
        "Note the date you submitted the request below."
      ],
      url: "https://www.whitepages.com/suppression-requests",
      lastChecked: "2026-11-15"
    },
    {
      id: "beenverified-optout",
      category: "broker",
      title: "BeenVerified opt-out",
      summary:
        "BeenVerified publishes a removal URL for people whose records appear in their consumer reports.",
      steps: [
        "Open their opt-out page.",
        "Enter the details their form asks for on their site only.",
        "Confirm by email if they require it.",
        "Re-check the site after their stated processing window."
      ],
      url: "https://www.beenverified.com/app/optout/search",
      lastChecked: "2026-11-12"
    },
    {
      id: "account-deletion",
      category: "accounts",
      title: "Close accounts you no longer need",
      summary:
        "Old accounts leak data through breaches and broker aggregation. Prefer each service's own settings or privacy center before third-party guides.",
      steps: [
        "List services where you still have an account.",
        "Open each service's privacy, data, or close-account page.",
        "Download any export you need before deletion.",
        "Log out everywhere and remove saved passwords if you delete the account."
      ],
      url: "",
      lastChecked: "2026-11-10"
    },
    {
      id: "device-sharing",
      category: "accounts",
      title: "Photos and files shared in public",
      summary:
        "Albums, drives, or posts set to public can be copied by brokers. Tighten sharing on the platform that hosts the file.",
      steps: [
        "Review cloud photo, drive, and social defaults.",
        "Set new uploads to private unless you mean to publish.",
        "Remove or restrict old public links.",
        "Record which platforms you changed in your checklist notes."
      ],
      url: "",
      lastChecked: "2026-11-10"
    },
    {
      id: "canada-pipeda",
      category: "official",
      title: "Canada: ask an organization to delete personal info",
      summary:
        "Under PIPEDA, you can challenge accuracy and request deletion when an organization no longer needs the data. Quebec uses a separate regime (Law 25).",
      steps: [
        "Write to the organization's privacy officer with your request.",
        "Cite PIPEDA access and correction rights if you are outside Quebec.",
        "Allow their stated response time before escalating.",
        "Use the Office of the Privacy Commissioner site if they refuse without grounds."
      ],
      url: "https://www.priv.gc.ca/en/privacy-topics/privacy-laws-in-canada/the-personal-information-protection-and-electronic-documents-act-pipeda/",
      lastChecked: "2026-11-22"
    },
    {
      id: "eu-gdpr-erasure",
      category: "official",
      title: "EU or UK: erasure request template",
      summary:
        "GDPR and UK GDPR Article 17 gives a right to erasure in many cases. Send a plain request to the controller's published contact.",
      steps: [
        "Identify the data controller from their privacy notice.",
        "Email or post a request asking for erasure and citing Article 17.",
        "Keep a copy of your message in the notes field below.",
        "Contact the lead supervisory authority only after a documented refusal."
      ],
      url: "https://gdpr.eu/right-to-be-forgotten/",
      lastChecked: "2026-11-22"
    }
  ];
})(typeof window !== "undefined" ? window : globalThis);
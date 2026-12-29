window.SCOUT_CONNECTIONS = {
  "studios": [
    {
      "studio": "Mega Crit",
      "title": "Slay the Spire 2",
      "domain": "megacrit.com",
      "hold": "",
      "routes": [],
      "approved_for_contact": false,
      "score": 55,
      "facts": [
        {
          "kind": "release",
          "detail": "Steam lists Mega Crit as developer and publisher, with a March 5, 2026 early access launch.",
          "url": "https://store.steampowered.com/app/2868840/Slay_the_Spire_2/"
        },
        {
          "kind": "sales",
          "detail": "The March 2026 studio newsletter reports three million units sold in the first week.",
          "url": "https://www.megacrit.com/news/2026-3-13-neowsletter-issue-20/"
        },
        {
          "kind": "staffing",
          "detail": "The public roster includes programmers and an art director. It does not specify employment status.",
          "url": "https://www.megacrit.com/about/"
        },
        {
          "kind": "qa",
          "detail": "Mega Crit tests changes on an opt-in beta branch that gets more frequent patches than the main release.",
          "url": "https://www.megacrit.com/news/2026-4-17-neowsletter-issue-21/"
        },
        {
          "kind": "art",
          "detail": "The June 2026 update added a Bestiary that displays enemy moves and animations.",
          "url": "https://www.megacrit.com/news/2026-6-19-neowsletter-issue-23/"
        },
        {
          "kind": "tools",
          "detail": "The studio describes an integrated mod loader from launch and later Steam Workshop support.",
          "url": "https://www.megacrit.com/news/2026-6-19-neowsletter-issue-23/"
        }
      ],
      "factors": {
        "art": 5,
        "release": 10,
        "sales": 15,
        "technology": 10,
        "workflow": 15
      },
      "role": "Tools lead",
      "direct": {
        "channel": "direct",
        "check": "Confirm the studio controls the proposed title and can discuss AI use.",
        "question": "For Slay the Spire 2, do your internal tools keep a history linking original assets to source revisions and shipped builds? If so, roughly how many?",
        "action": "Check for internal version history first. Public modding tools alone cannot establish it.",
        "stop": "Stop if only community content survives or exports depend on restricted tools.",
        "coach_question": null,
        "opening": "We’d like to license a sample of production records for a paid AI evaluation. For Slay the Spire 2, do your internal tools keep a history linking original assets to source revisions and shipped builds? If so, roughly how many? No files needed.",
        "access_check": "Check the studio’s own business intake for licensing inquiries. Confirm the legal entity, recipient, permission and opt-outs before a human reviews the wording."
      },
      "source": "https://www.megacrit.com/news/2026-6-19-neowsletter-issue-23/",
      "signal": "The studio describes an integrated mod loader from launch and later Steam Workshop support."
    },
    {
      "studio": "Sandfall Interactive",
      "title": "Clair Obscur: Expedition 33",
      "domain": "sandfall.co",
      "hold": "",
      "routes": [
        {
          "partner": "QLOC",
          "channel": "qa",
          "role": "QA account lead",
          "evidence": "relationship",
          "signal": "QLOC lists Expedition 33 as a quality assurance project for Sandfall.",
          "source": "https://q-loc.com/projects/",
          "action": "Offer to fund a small retest using internal cases, with the studio choosing the scope.",
          "stop": "Stop without a current studio relationship and permission from both parties.",
          "trigger": "a scheduled regression or post-release review",
          "access": "Check whether QLOC still works with Sandfall Interactive and has permission to offer an introduction at a scheduled regression or post-release review.",
          "intro": "Could your QA account lead check who commissioned testing on Clair Obscur: Expedition 33 and whether they would pass a paid AI retest proposal to the studio? Let the studio opt in directly. Please share no contacts or files.",
          "offer": "We could start with a paid AI evaluation of test results.",
          "question": "For Clair Obscur: Expedition 33, how many staff test cases link a failing run to a fixed build and a passing run?",
          "sample": "Count comparable tests on two builds with the same inputs.",
          "sample_stop": "Stop if the results belong to an outside tester without a documented grant.",
          "opening": "We could start with a paid AI evaluation of test results. For Clair Obscur: Expedition 33, how many staff test cases link a failing run to a fixed build and a passing run? No files needed."
        },
        {
          "partner": "Kepler Interactive",
          "channel": "publisher",
          "role": "Portfolio producer",
          "evidence": "relationship",
          "signal": "Sandfall names Kepler Interactive as publisher of its debut game, Expedition 33.",
          "source": "https://www.sandfall.co/",
          "action": "Give each developer a one-page list of records it could license separately from distribution.",
          "stop": "Stop if the label can only distribute the game and has no current introduction route.",
          "trigger": "a scheduled catalog or rights review",
          "access": "Check whether Kepler Interactive still works with Sandfall Interactive and has permission to offer an introduction at a scheduled catalog or rights review.",
          "intro": "At your next catalog review, could you offer the producer of Clair Obscur: Expedition 33 a private discussion about a paid AI evaluation, separate from distribution rights? Let the studio opt in directly. Please share no contacts or files.",
          "offer": "We could start with a paid AI evaluation of test results.",
          "question": "For Clair Obscur: Expedition 33, how many staff test cases link a failing run to a fixed build and a passing run?",
          "sample": "Count comparable tests on two builds with the same inputs.",
          "sample_stop": "Stop if the results belong to an outside tester without a documented grant.",
          "opening": "We could start with a paid AI evaluation of test results. For Clair Obscur: Expedition 33, how many staff test cases link a failing run to a fixed build and a passing run? No files needed."
        }
      ],
      "approved_for_contact": false,
      "score": 45,
      "facts": [
        {
          "kind": "release",
          "detail": "Sandfall reports that Clair Obscur: Expedition 33 launched in April 2025.",
          "url": "https://www.expedition33.com/post/thank-you-from-sandfall-interactive"
        },
        {
          "kind": "sales",
          "detail": "The official first-anniversary update reports eight million copies sold.",
          "url": "https://www.expedition33.com/post/1st-anniversary-of-clair-obscur-expedition-33"
        },
        {
          "kind": "staffing",
          "detail": "The production roster includes a QA coordinator, environment artists and gameplay programmers. It does not state total employment.",
          "url": "https://www.sandfall.co/team"
        },
        {
          "kind": "qa",
          "detail": "QA observed displaced character models when Photo Mode opened after characters had spent time off screen.",
          "url": "https://www.expedition33.com/post/expedition-33-dev-blog-photo-mode"
        },
        {
          "kind": "patch",
          "detail": "Patch 1.3.0 removed placeholder textures near Chromatic Boucheclier and its battle arena.",
          "url": "https://www.expedition33.com/post/patch-1-3-0-is-now-live"
        },
        {
          "kind": "tickets",
          "detail": "The patch notes direct players to a Typeform bug form. The page does not identify an internal tracker.",
          "url": "https://www.expedition33.com/post/patch-1-3-0-is-now-live"
        }
      ],
      "factors": {
        "history": 5,
        "release": 10,
        "sales": 15,
        "workflow": 15
      },
      "role": "QA producer",
      "direct": {
        "channel": "direct",
        "check": "Confirm the studio controls the proposed title and can discuss AI use.",
        "question": "For Clair Obscur: Expedition 33, does the team keep its own issue records? If so, how many link a change, a build and a passing retest?",
        "action": "Take one patch and count staff-written reproductions with both build IDs.",
        "stop": "Exclude player submissions. Stop if the fix cannot be joined to the report.",
        "coach_question": null,
        "opening": "We’d like to license a sample of resolved bugs for a paid AI evaluation. For Clair Obscur: Expedition 33, does the team keep its own issue records? If so, how many link a change, a build and a passing retest? No files needed.",
        "access_check": "Check the studio’s own business intake for licensing inquiries. Confirm the legal entity, recipient, permission and opt-outs before a human reviews the wording."
      },
      "source": "https://www.expedition33.com/post/patch-1-3-0-is-now-live",
      "signal": "The patch notes direct players to a Typeform bug form. The page does not identify an internal tracker."
    },
    {
      "studio": "Unfrozen",
      "title": "Heroes of Might & Magic: Olden Era",
      "domain": "unfrozen.studio",
      "hold": "",
      "routes": [
        {
          "partner": "Hooded Horse",
          "channel": "publisher",
          "role": "Portfolio producer",
          "evidence": "relationship",
          "signal": "The developer lists Hooded Horse and Ubisoft as co-publishers of Olden Era.",
          "source": "https://unfrozen.studio/press-kit/",
          "action": "Give each developer a one-page list of records it could license separately from distribution.",
          "stop": "Stop if the label can only distribute the game and has no current introduction route.",
          "trigger": "a scheduled catalog or rights review",
          "access": "Check whether Hooded Horse still works with Unfrozen and has permission to offer an introduction at a scheduled catalog or rights review.",
          "intro": "At your next catalog review, could you offer the producer of Heroes of Might & Magic: Olden Era a private discussion about a paid AI evaluation, separate from distribution rights? Let the studio opt in directly. Please share no contacts or files.",
          "offer": "We could start with a paid AI evaluation of patch history.",
          "question": "For Heroes of Might & Magic: Olden Era, how many fixes from one update still have a ticket, source change and QA sign-off?",
          "sample": "Start with one change log and count fixes traceable to internal records.",
          "sample_stop": "A public change log alone is insufficient. Stop without underlying records.",
          "opening": "We could start with a paid AI evaluation of patch history. For Heroes of Might & Magic: Olden Era, how many fixes from one update still have a ticket, source change and QA sign-off? No files needed."
        },
        {
          "partner": "QLOC",
          "channel": "qa",
          "role": "QA account lead",
          "evidence": "relationship",
          "signal": "QLOC lists QA and localization work on Olden Era for Hooded Horse and Ubisoft.",
          "source": "https://q-loc.com/projects/",
          "action": "Offer to fund a small retest using internal cases, with the studio choosing the scope.",
          "stop": "Stop without a current studio relationship and permission from both parties.",
          "trigger": "a scheduled regression or post-release review",
          "access": "Check whether QLOC still works with Unfrozen and has permission to offer an introduction at a scheduled regression or post-release review.",
          "intro": "Could your QA account lead check who commissioned testing on Heroes of Might & Magic: Olden Era and whether they would pass a paid AI retest proposal to the studio? Let the studio opt in directly. Please share no contacts or files.",
          "offer": "We could start with a paid AI evaluation of patch history.",
          "question": "For Heroes of Might & Magic: Olden Era, how many fixes from one update still have a ticket, source change and QA sign-off?",
          "sample": "Start with one change log and count fixes traceable to internal records.",
          "sample_stop": "A public change log alone is insufficient. Stop without underlying records.",
          "opening": "We could start with a paid AI evaluation of patch history. For Heroes of Might & Magic: Olden Era, how many fixes from one update still have a ticket, source change and QA sign-off? No files needed."
        },
        {
          "partner": "Ubisoft",
          "channel": "publisher",
          "role": "Portfolio producer",
          "evidence": "relationship",
          "signal": "Unfrozen names Ubisoft alongside Hooded Horse on the Olden Era press sheet.",
          "source": "https://unfrozen.studio/press-kit/",
          "action": "Give each developer a one-page list of records it could license separately from distribution.",
          "stop": "Stop if the label can only distribute the game and has no current introduction route.",
          "trigger": "a scheduled catalog or rights review",
          "access": "Check whether Ubisoft still works with Unfrozen and has permission to offer an introduction at a scheduled catalog or rights review.",
          "intro": "At your next catalog review, could you offer the producer of Heroes of Might & Magic: Olden Era a private discussion about a paid AI evaluation, separate from distribution rights? Let the studio opt in directly. Please share no contacts or files.",
          "offer": "We could start with a paid AI evaluation of patch history.",
          "question": "For Heroes of Might & Magic: Olden Era, how many fixes from one update still have a ticket, source change and QA sign-off?",
          "sample": "Start with one change log and count fixes traceable to internal records.",
          "sample_stop": "A public change log alone is insufficient. Stop without underlying records.",
          "opening": "We could start with a paid AI evaluation of patch history. For Heroes of Might & Magic: Olden Era, how many fixes from one update still have a ticket, source change and QA sign-off? No files needed."
        }
      ],
      "approved_for_contact": false,
      "score": 40,
      "facts": [
        {
          "kind": "release",
          "detail": "The title entered early access on April 30, 2026.",
          "url": "https://unfrozen.studio/press-kit/"
        },
        {
          "kind": "sales",
          "detail": "Unfrozen reports over a million copies of Olden Era sold on Steam.",
          "url": "https://unfrozen.studio/about/"
        },
        {
          "kind": "staffing",
          "detail": "Unfrozen reports 50+ team members without a breakdown of employees and contractors.",
          "url": "https://unfrozen.studio/about/"
        },
        {
          "kind": "tools",
          "detail": "The studio lists custom map tools and a pre-release map editor for players.",
          "url": "https://unfrozen.studio/press-kit/"
        },
        {
          "kind": "patch",
          "detail": "The October 29, 2026 update fixed map and battle animation speed settings resetting on match restart.",
          "url": "https://unfrozen.studio/news/new-damage-formula-updated-matchmaking-smarter-ai-enemies-new-creatures/"
        }
      ],
      "factors": {
        "history": 5,
        "release": 10,
        "sales": 15,
        "technology": 10
      },
      "role": "Tools lead",
      "direct": {
        "channel": "direct",
        "check": "Confirm the studio controls the proposed title and can discuss AI use.",
        "question": "For Heroes of Might & Magic: Olden Era, do your internal tools keep a history linking original assets to source revisions and shipped builds? If so, roughly how many?",
        "action": "Check for internal version history first. Public modding tools alone cannot establish it.",
        "stop": "Stop if only community content survives or exports depend on restricted tools.",
        "coach_question": null,
        "opening": "We’d like to license a sample of production records for a paid AI evaluation. For Heroes of Might & Magic: Olden Era, do your internal tools keep a history linking original assets to source revisions and shipped builds? If so, roughly how many? No files needed.",
        "access_check": "Check the studio’s own business intake for licensing inquiries. Confirm the legal entity, recipient, permission and opt-outs before a human reviews the wording."
      },
      "source": "https://unfrozen.studio/press-kit/",
      "signal": "The studio lists custom map tools and a pre-release map editor for players."
    },
    {
      "studio": "Mohawk Games",
      "title": "Old World",
      "domain": "mohawkgames.com",
      "hold": "",
      "routes": [
        {
          "partner": "Hooded Horse",
          "channel": "publisher",
          "role": "Portfolio producer",
          "evidence": "relationship",
          "signal": "Hooded Horse identifies itself as publisher of Old World and lists the May 2022 release.",
          "source": "https://hoodedhorse.com/games/old-world",
          "action": "Give each developer a one-page list of records it could license separately from distribution.",
          "stop": "Stop if the label can only distribute the game and has no current introduction route.",
          "trigger": "a scheduled catalog or rights review",
          "access": "Check whether Hooded Horse still works with Mohawk Games and has permission to offer an introduction at a scheduled catalog or rights review.",
          "intro": "At your next catalog review, could you offer the producer of Old World a private discussion about a paid AI evaluation, separate from distribution rights? Let the studio opt in directly. Please share no contacts or files.",
          "offer": "We could start with a paid AI evaluation of production records.",
          "question": "For Old World, do your internal tools keep a history linking original assets to source revisions and shipped builds? If so, roughly how many?",
          "sample": "Check for internal version history first. Public modding tools alone cannot establish it.",
          "sample_stop": "Stop if only community content survives or exports depend on restricted tools.",
          "opening": "We could start with a paid AI evaluation of production records. For Old World, do your internal tools keep a history linking original assets to source revisions and shipped builds? If so, roughly how many? No files needed."
        }
      ],
      "approved_for_contact": false,
      "score": 35,
      "facts": [
        {
          "kind": "release",
          "detail": "Mohawk announced the July 1, 2021 launch of Old World on the Epic Games Store.",
          "url": "https://mohawkgames.com/2021/07/01/old-world-releases-today/"
        },
        {
          "kind": "sales",
          "detail": "The publisher links to paid editions on Steam, GOG and Epic. Unit sales are undisclosed on this page.",
          "url": "https://hoodedhorse.com/games/old-world"
        },
        {
          "kind": "staffing",
          "detail": "Mohawk lists eight team profiles, including art and programming. The page gives no company-wide employee count.",
          "url": "https://mohawkgames.com/team/"
        },
        {
          "kind": "replay",
          "detail": "Update 100 addressed lost replay data in cloud games, unit animation errors and duplicate text in team replays.",
          "url": "https://mohawkgames.com/2022/11/10/old-world-update-100/"
        },
        {
          "kind": "tools",
          "detail": "The November 2022 update also fixed a Map Editor save bug.",
          "url": "https://mohawkgames.com/2022/11/10/old-world-update-100/"
        }
      ],
      "factors": {
        "release": 10,
        "sales": 15,
        "technology": 10
      },
      "role": "Playtest lead",
      "direct": {
        "channel": "direct",
        "check": "Confirm the studio controls the proposed title and can discuss AI use.",
        "question": "For Old World, do any internal playtests include video, timed inputs and an exact build ID? A rough count would help.",
        "action": "Use a single internal session to check the input clock before estimating volume.",
        "stop": "Stop if player data cannot be separated or the clocks do not align.",
        "coach_question": null,
        "opening": "We’d like to license a sample of recorded test runs for a paid AI evaluation. For Old World, do any internal playtests include video, timed inputs and an exact build ID? A rough count would help. No files needed.",
        "access_check": "Check the studio’s own business intake for licensing inquiries. Confirm the legal entity, recipient, permission and opt-outs before a human reviews the wording."
      },
      "source": "https://mohawkgames.com/2022/11/10/old-world-update-100/",
      "signal": "Update 100 addressed lost replay data in cloud games, unit animation errors and duplicate text in team replays."
    },
    {
      "studio": "Eremite Games",
      "title": "Against the Storm",
      "domain": "eremitegames.com",
      "hold": "Published team appears below ten. Recheck staffing.",
      "routes": [],
      "approved_for_contact": false,
      "facts": [
        {
          "kind": "staffing",
          "detail": "Eremite describes itself as a team of six on its studio homepage.",
          "url": "https://eremitegames.com/",
          "count": 6
        }
      ]
    }
  ],
  "partners": [
    {
      "partner": "Hooded Horse",
      "roles": [
        "publisher"
      ],
      "studios": [
        "Mohawk Games",
        "Unfrozen"
      ],
      "links": [
        {
          "studio": "Mohawk Games",
          "title": "Old World",
          "channel": "publisher",
          "source": "https://hoodedhorse.com/games/old-world",
          "signal": "Hooded Horse identifies itself as publisher of Old World and lists the May 2022 release."
        },
        {
          "studio": "Unfrozen",
          "title": "Heroes of Might & Magic: Olden Era",
          "channel": "publisher",
          "source": "https://unfrozen.studio/press-kit/",
          "signal": "The developer lists Hooded Horse and Ubisoft as co-publishers of Olden Era."
        }
      ],
      "additional": [
        "Mohawk Games",
        "Unfrozen"
      ],
      "overlaps": []
    },
    {
      "partner": "QLOC",
      "roles": [
        "qa"
      ],
      "studios": [
        "Sandfall Interactive",
        "Unfrozen"
      ],
      "links": [
        {
          "studio": "Sandfall Interactive",
          "title": "Clair Obscur: Expedition 33",
          "channel": "qa",
          "source": "https://q-loc.com/projects/",
          "signal": "QLOC lists Expedition 33 as a quality assurance project for Sandfall."
        },
        {
          "studio": "Unfrozen",
          "title": "Heroes of Might & Magic: Olden Era",
          "channel": "qa",
          "source": "https://q-loc.com/projects/",
          "signal": "QLOC lists QA and localization work on Olden Era for Hooded Horse and Ubisoft."
        }
      ],
      "additional": [
        "Sandfall Interactive"
      ],
      "overlaps": [
        "Unfrozen"
      ]
    },
    {
      "partner": "Kepler Interactive",
      "roles": [
        "publisher"
      ],
      "studios": [
        "Sandfall Interactive"
      ],
      "links": [
        {
          "studio": "Sandfall Interactive",
          "title": "Clair Obscur: Expedition 33",
          "channel": "publisher",
          "source": "https://www.sandfall.co/",
          "signal": "Sandfall names Kepler Interactive as publisher of its debut game, Expedition 33."
        }
      ],
      "additional": [],
      "overlaps": [
        "Sandfall Interactive"
      ]
    },
    {
      "partner": "Ubisoft",
      "roles": [
        "publisher"
      ],
      "studios": [
        "Unfrozen"
      ],
      "links": [
        {
          "studio": "Unfrozen",
          "title": "Heroes of Might & Magic: Olden Era",
          "channel": "publisher",
          "source": "https://unfrozen.studio/press-kit/",
          "signal": "Unfrozen names Ubisoft alongside Hooded Horse on the Olden Era press sheet."
        }
      ],
      "additional": [],
      "overlaps": [
        "Unfrozen"
      ]
    }
  ],
  "summary": {
    "studios": 5,
    "holds": 1,
    "direct": 4,
    "with_partner": 3,
    "direct_only": 1,
    "relationships": 6,
    "partners": 4,
    "channels": {
      "publisher": 4,
      "qa": 2
    },
    "approved_for_contact": 0
  },
  "sending_enabled": false,
  "human_review_only": true,
  "automatic_activation": false,
  "purchase_enabled": false,
  "without_credits": {
    "studios": 5,
    "holds": 1,
    "direct": 4,
    "with_partner": 0,
    "direct_only": 4,
    "relationships": 0,
    "partners": 0,
    "channels": {},
    "approved_for_contact": 0
  },
  "decline_scenarios": [
    {
      "partner": "Hooded Horse",
      "remaining": 2,
      "direct_fallback": [
        "Mohawk Games"
      ]
    },
    {
      "partner": "QLOC",
      "remaining": 3,
      "direct_fallback": []
    },
    {
      "partner": "Kepler Interactive",
      "remaining": 3,
      "direct_fallback": []
    },
    {
      "partner": "Ubisoft",
      "remaining": 3,
      "direct_fallback": []
    }
  ]
};

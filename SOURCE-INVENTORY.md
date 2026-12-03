# Web source inventory — 2026-12-04

ตรวจ remote ด้วย git ls-remote ในรอบส่งมอบ ไม่ได้ตรวจ prod หรือรับรองผลเทสของแต่ละหัว

| งาน/เลน | repo | branch/ref ที่รับช่วง | commit ต้นทาง | ผลตรวจ remote |
|---|---|---|---|---|
| bot_coin_server | SoloCode228/Durango-Renewal | bot/coin-server-pick | ba5eaefaf322723bfd47c8c7d9796b60c2d5505a | หัวตรง remote |
| classic_relink_replace_empty | solocode-TH/durango-classic-server | web/webaccount-replace-empty | 0d7a056bef8845a2d95a35445f34a443c1230cd9 | หัวตรง remote |
| classic_web_link_discord | SoloCode228/Durango-Web | web/email-link-discord | 90a46a6bf416c1722f9fa4752ee95fc465bea04c | หัวตรง remote |
| classic_webaccount_relink | solocode-TH/durango-classic-server | web/webaccount-relink | 6d9034c277e8c5267018c281e855710ad04a99bb | หัวตรง remote |
| dashboard_team_ui | solocode-TH/durango-team | feat/dashboard-team-ui | 569b903932745e3a605a5aeedc539d0408a82257 | หัวตรง remote |
| dead_key_mod_cleanup | solocode-TH/durango-classic-server | wip/20261201/dead_key_mod_cleanup | fb72d3de654f42197b465db42b853f548bf9c8bc | หัวตรง remote |
| gamehelp_kb_md | solocode-TH/durango-classic-server | web/gamehelp-kb-md | a1fdf20c7959e282ccde3184e1e5dcddc4c073f0 | หัวตรง remote |
| hub_strip_doc_keys | solocode-TH/durango-classic-server | classic/hub-strip-doc-keys | 29035fae60c8337239ea9ad92cf3e4fbacbc862b | หัวตรง remote |
| i18n_mod_const | solocode-TH/durango-classic-server | classic/i18n-mod-const | 9d5db1acc0cf8fb79eaadbefabedf51d5c4dfbef | หัวตรง remote |
| i18n_r23_render | solocode-TH/durango-team | wip/20261202/i18n_r23_render | 75398bee9884c69aad71f3fbb5f92ed7ab5c079c | หัวตรง remote |
| id_base_path | solocode-TH/durango-renewal-server | fix/issue29-identity-guard | f47e44a496e7e07b45d71d057000a818868f4593 | remote head สืบทอด commit นี้ |
| issue29_identity_guard | solocode-TH/durango-renewal-server | fix/issue29-identity-guard | 4ca29b5da4c148a90475c54ce420a96d59c71509 | หัวตรง remote |
| issue29_web_rehearsal | solocode-TH/durango-renewal-server | wip/20261204/issue29_web_rehearsal | 873988669d469e7a871c94fc089e157fa19b4b2f | หัวตรง remote |
| session_audit_log | SoloCode228/Durango-OffServer | wip/20261130/session_audit_log | 1dbf0756e3fc24266af2d26d399d413c235f4ef5 | หัวตรง repo คลังเดิม; repo ใหม่ไม่มี ref นี้ |
| solocode_status_proxy | SoloCode228/Durango-Web | web/solocode-status-proxy | 938e64c154fcae672462bd9af1cfa964083d1ca8 | หัวตรง remote |
| status_origins_e2e_fix | solocode-TH/durango-renewal-server | fix/status-origins-e2e-cleanup | ba8b3d6cfeb800cca22f422e4aa1a015156ef781 | หัวตรง remote |
| transfer_topup_total | SoloCode228/Durango-Renewal | bot/transfer-topup-total | a0f1bd4640a5911f551211f35c916ef9ade8235c | หัวตรง remote |
| web_e2e_portal | SoloCode228/Durango-OffServer-Client | — | e67f3bc16dff1f308a71cc9fce02021c322d0e0e | ยังไม่พบ live ref; เก็บ code-only snapshot แยก |
| web_login_browser_log | solocode-TH/durango-renewal-server | web/login-browser-log | 0165e617b073c09d9430bbcf6099646b1cb4a2ab | หัวตรง remote |
| web_pages_viewer | solocode-TH/durango-classic-server | classic/web-pages-viewer | f08405a52b185b29a801880235132416589a931c | หัวตรง remote |
| wiki_guide_content | solocode-TH/durango-player-wiki | guide/content-fill | 731ae193aa31d26cc9dced7284bfd0ea5888efb9 | หัวตรง remote |

## ของ local ที่ต้องรู้
- dead_key_mod_cleanup: lock/ledger ยังไม่ commit เดิม; สำรองเป็น patch แยก ไม่แก้เลนต้นทาง
- classic_web_link_discord และ session_audit_log: SDK overrides สำหรับเครื่องเดิมยัง local; ไม่ใช่ product fix ให้ติดตั้ง SDK ตาม repo บนเครื่องใหม่ ไม่คัด binary/cache
- #29: source/SQLite rehearsal มี GitHub แล้ว; ตัวรันใหม่อยู่ code-only snapshot; C# หัว4ca29b5ยัง NOT_RUN
- ไฟล์ฐาน, SQL ที่ระบุผู้เล่น, credentials/env, raw logs, cookies, reports/screenshots ที่ระบุตัว และข้อมูลจากเครื่องจริงคงภายใน: ให้ผู้มีสิทธิ์ส่งเข้ารหัสและเทียบ hash ผ่านมะลิ ห้ามแนบ Issue/PR
- สาขา code-only มีเพียงไฟล์ส่งมอบ ไม่สืบประวัติที่ติดด่าน HIGH และไม่ใช่ release tree

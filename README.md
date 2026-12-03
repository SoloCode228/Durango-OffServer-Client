# Code-only handoff snapshot — Web Engineer — 2026-12-04

สาขา WIP สำรองไฟล์ปลอดภัย ไม่ใช่ release/PR สำหรับ merge ไม่สืบประวัติเดิมที่สแกนพบ HIGH
ไม่ลบหรือเขียนประวัติเดิมใหม่ ไม่เปลี่ยน main/integ/หัว PR งานเดิม
ให้เปิดงานในเลนจากหัวฐานที่ระบุ แล้วนำเฉพาะ patch/tools ที่ต้องใช้ไปทวนและทดสอบตามคิวเดิมก่อนส่ง CR
ไม่รันตัวรันเก่าหรือตัวตั้งเวลาที่เก็บเป็น .txt โดยตรง ห้าม deploy/กู้บัญชี/ใช้ prod จากสาขานี้
ไม่มีฐาน/env/credentials/session/logดิบ/ข้อมูลผู้เล่น; ข้อมูลจำกัดสิทธิ์รับช่วงผ่านมะลิแยกจาก GitHub
รอบนี้ตรวจ syntax และข้อมูลก่อนเผยแพร่เท่านั้น ไม่รับรอง C#/integration/runtime PASS


Portal source snapshot จาก e67f3bc16dff1f308a71cc9fce02021c322d0e0e เลน web_e2e_portal; ยังไม่พบ remote ref ที่เก็บหัวนี้ จึงแยก snapshot code/assets/tests ไว้ ไม่ build client ไม่ส่งโรส ไม่ deploy ผลทดสอบรอบนี้ NOT_RUN

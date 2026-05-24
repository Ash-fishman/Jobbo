"""
WhatsApp scraper — manual step required.

WhatsApp does not have an official API for reading group messages.
The recommended approach is Baileys (Node.js):
  https://github.com/WhiskeySockets/Baileys

Setup steps:
1. Create a Node.js project alongside this one.
2. Install Baileys: npm install @whiskeysockets/baileys
3. Use Baileys to listen to target groups and write matching messages
   to a shared SQLite database or a watch folder as JSON files.
4. Point this agent's web_crawler or csv_parser at those JSON files.

This file is intentionally left as a placeholder.
"""

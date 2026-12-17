import unittest, subprocess, json
from pathlib import Path

class Calendar(unittest.TestCase):
    def test_export(self):
        result = subprocess.check_output(['node','-e',r"""
const {calendarText}=require('./sources/engine/ENGN-Calendar.js');
const event={uid:'one',date:'2028-02-29',title:'é'.repeat(90)+',;\\\nBEGIN:VEVENT'};
require('node:assert').throws(()=>calendarText([{...event,date:'2027-02-29'}]));
process.stdout.write(JSON.stringify(calendarText([event,event])));
"""],cwd=Path(__file__).resolve().parents[2])
        s=json.loads(result)
        self.assertTrue(all(len(x.encode())<=75 for x in s.split('\r\n')))
        lines=s.replace('\r\n ','').split('\r\n')
        self.assertEqual(lines.count('BEGIN:VEVENT'),1)
        self.assertIn('DTEND;VALUE=DATE:20280301', lines)
        self.assertIn('SUMMARY:'+'é'*90+r'\,\;\\\nBEGIN:VEVENT',lines)

import tempfile
import unittest
from pathlib import Path
from irdb_parser import parse_ir_file

class ParserTest(unittest.TestCase):
    def test_metadata_is_not_a_command(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "tv.ir"
            path.write_text("Filetype: IR signals file\nVersion: 1\n# comment\nname: Power\ntype: parsed\nprotocol: NEC\nname: Volume\ncommand: 01\n")
            commands = parse_ir_file(path)
            self.assertEqual([c["name"] for c in commands], ["Power", "Volume"])
            self.assertNotIn("Filetype", commands[0])
            self.assertEqual(parse_ir_file(path.parent / "missing.ir"), [])

if __name__ == "__main__":
    unittest.main()

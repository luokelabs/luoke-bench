"""python3 -m unittest discover -s ime/voice/tests"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import run_voice  # noqa: E402


class CnNumberTest(unittest.TestCase):
    def check(self, cases):
        for s, want in cases:
            with self.subTest(s=s):
                self.assertEqual(run_voice.cn_number(s), want)

    def test_plain(self):
        self.check([("三", "3"), ("十", "10"), ("十二", "12"), ("二十", "20"), ("二十五", "25"), ("一百", "100"),
                    ("两百", "200"), ("一百零五", "105"), ("一千零五", "1005"), ("一千零十", "1010"), ("一千零五十", "1050"),
                    ("两千九百九十", "2990"), ("一五零", "150"), ("一二三", "123")])

    def test_trailing_digit(self):
        # 口语省掉末位单位：三千五是 3500，不是 3005
        self.check([("三千五", "3500"), ("一百五", "150"), ("两千九百九", "2990"), ("两百五", "250"), ("十五", "15")])

    def test_wan(self):
        self.check([("一万", "10000"), ("三万五", "35000"), ("十二万三千", "123000"), ("一万二千五", "12500"),
                    ("一万二", "12000"), ("三十万", "300000"), ("两万", "20000"), ("一万零五", "10005"),
                    ("一万零五百", "10500"), ("一百万", "1000000")])

    def test_decimal(self):
        self.check([("三点五", "3.5"), ("十二点零五", "12.05"), ("两千点五", "2000.5")])

    def test_not_numbers(self):
        self.check([("", None), ("万", None), ("千百", None), ("三千五五", None), ("一万万", None), ("两三千", None), ("三点", None)])


if __name__ == "__main__":
    unittest.main()

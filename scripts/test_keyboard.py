import unittest

from keyboard import quit_chord


class QuitChordTests(unittest.TestCase):
    def test_modifier_is_held_across_keypress_and_both_keys_are_released(self):
        events = []

        def xdo(*args, **kwargs):
            events.append(args)
            return "42" if args == ("getwindowfocus",) else ""

        quit_chord("42", xdo, lambda seconds: events.append(("wait", seconds)))
        keys = [event for event in events if event[0] != "getwindowfocus"]
        self.assertEqual(keys, [
            ("windowactivate", "--sync", "42"),
            ("keydown", "Control_L"), ("wait", 0.15),
            ("keydown", "q"), ("wait", 0.15),
            ("keyup", "q"), ("keyup", "Control_L"),
        ])

    def test_wrong_window_never_receives_keys(self):
        events = []

        def xdo(*args, **kwargs):
            events.append(args)
            return "99"

        with self.assertRaisesRegex(RuntimeError, "lost focus"):
            quit_chord("42", xdo)
        self.assertFalse(any(event[0] == "keydown" for event in events))

    def test_focus_loss_while_modifier_is_held_releases_it_without_pressing_q(self):
        events = []
        focus = iter(("42", "42", "99"))

        def xdo(*args, **kwargs):
            events.append(args)
            return next(focus) if args == ("getwindowfocus",) else ""

        with self.assertRaisesRegex(RuntimeError, "lost focus"):
            quit_chord("42", xdo, lambda _: None)
        self.assertNotIn(("keydown", "q"), events)
        self.assertEqual(events[-1], ("keyup", "Control_L"))

    def test_failed_key_dispatch_releases_both_keys(self):
        events = []

        def xdo(*args, **kwargs):
            events.append(args)
            if args == ("keydown", "q"):
                raise RuntimeError("dispatch failed")
            return "42"

        with self.assertRaisesRegex(RuntimeError, "dispatch failed"):
            quit_chord("42", xdo, lambda _: None)
        self.assertEqual(events[-2:], [("keyup", "q"), ("keyup", "Control_L")])


if __name__ == "__main__":
    unittest.main()

import unittest
import math
from simpn.simulator import DecProblem, SimProblem, SimToken, SimVarQueue
from simpn.reporters import Reporter, OutputReporter
import simpn.prototypes as prototype
from random import randint
from unittest.mock import patch


class TestBasics(unittest.TestCase):

    def test_bpmn_start_event_accepts_single_token_or_single_token_list(self):
        for behavior, result_kind in (
            (lambda case: SimToken((case, "direct")), "direct"),
            (lambda case: [SimToken((case, "list"))], "list"),
        ):
            problem = SimProblem()
            outgoing = problem.add_var("outgoing")
            start = prototype.BPMNStartEvent(
                problem, [], [outgoing], "start", 1, behavior=behavior
            )

            generated = start.events[0].behavior("start0")

            self.assertIsInstance(generated[1], SimToken)
            self.assertEqual(generated[1].value, ("start0", result_kind))

    def test_bpmn_start_event_rejects_invalid_behavior_result(self):
        for result in ([], [SimToken("a"), SimToken("b")], [None], "invalid"):
            for takes_id in (False, True):
                with self.subTest(result=result, takes_id=takes_id):
                    problem = SimProblem()
                    outgoing = problem.add_var("outgoing")
                    behavior = (lambda case: result) if takes_id else (lambda: result)
                    start = prototype.BPMNStartEvent(
                        problem, [], [outgoing], "start", 1, behavior=behavior
                    )

                    with self.assertRaisesRegex(TypeError, "exactly one SimToken"):
                        start.events[0].behavior("start0")

    def test_bpmn_start_event_zero_argument_behavior_wraps_case_data(self):
        for behavior in (lambda: SimToken("data"), lambda: [SimToken("data")]):
            problem = SimProblem()
            outgoing = problem.add_var("outgoing")
            prototype.BPMNStartEvent(problem, [], [outgoing], "start", 2, behavior=behavior)

            problem.step()
            problem.step()

            self.assertEqual(list(outgoing.marking), [
                SimToken(("start0", "data")), SimToken(("start1", "data"), time=2)
            ])

    def test_bpmn_start_event_routes_multiple_tokens(self):
        for takes_id in (False, True):
            with self.subTest(takes_id=takes_id):
                problem = SimProblem()
                case = problem.add_var("case")
                extra = problem.add_var("extra")
                behavior = (
                    (lambda case_id: [SimToken(case_id), SimToken(case_id, delay=3)])
                    if takes_id else
                    (lambda: [SimToken("data"), SimToken("extra", delay=3)])
                )
                prototype.BPMNStartEvent(problem, [], [case, extra], "start", 5, behavior=behavior)

                problem.step()

                self.assertEqual(list(case.marking), [
                    SimToken("start0" if takes_id else ("start0", "data"))
                ])
                self.assertEqual(list(extra.marking), [
                    SimToken("start0" if takes_id else "extra", time=3)
                ])

    def test_bpmn_start_event_samples_interarrival_before_behavior(self):
        calls = []
        problem = SimProblem()
        outgoing = problem.add_var("outgoing")

        def interarrival():
            calls.append("interarrival")
            return 1

        def behavior(case):
            calls.append(case)
            return SimToken(case)

        prototype.BPMNStartEvent(problem, [], [outgoing], "start", interarrival, behavior)
        problem.step()
        self.assertEqual(calls, ["interarrival", "start0"])

    def test_bpmn_start_event_requires_a_token_for_each_outgoing(self):
        problem = SimProblem()
        outgoing = [problem.add_var("case"), problem.add_var("extra")]
        with self.assertRaisesRegex(TypeError, "multiple outgoing variables require a behavior"):
            prototype.BPMNStartEvent(problem, [], outgoing, "no_behavior", 1)

        for result in (SimToken("case"), [SimToken("case")], [SimToken("case"), None]):
            start = prototype.BPMNStartEvent(
                problem, [], outgoing, "start" + str(len(problem.prototypes)), 1,
                behavior=lambda case: result,
            )
            with self.assertRaisesRegex(TypeError, "exactly one SimToken"):
                start.events[0].behavior(start.get_id() + "0")

    def test_event_based_gateway_routes_and_validates_like_exclusive_split(self):
        problem = SimProblem()
        incoming = problem.add_var("incoming")
        first = problem.add_var("first")
        second = problem.add_var("second")
        gateway = prototype.BPMNEventBasedGateway(
            problem, [incoming], [first, second], "choice",
            lambda case: [SimToken(case), None] if case == "first" else [None, SimToken(case)],
        )
        incoming.put("first")
        incoming.put("second")
        problem.simulate(1)

        self.assertEqual(list(first.marking), [SimToken("first")])
        self.assertEqual(list(second.marking), [SimToken("second")])
        self.assertEqual(gateway.get_description()[0][0], "choice: BPMNEventBasedGateway")

        with self.assertRaises(TypeError):
            prototype.BPMNEventBasedGateway(problem, [incoming], [first], "invalid", lambda c: [SimToken(c)])
        invalid_gateway = prototype.BPMNEventBasedGateway(
            problem, [incoming], [first, second], "invalid",
            lambda c: [SimToken(c), SimToken(c)],
        )
        with self.assertRaisesRegex(TypeError, "exactly one SimToken"):
            invalid_gateway.events[0].behavior("case")

    @unittest.skipUnless(prototype.VISUALIZATION_AVAILABLE, "visualization dependencies unavailable")
    def test_event_based_gateway_marker_scales(self):
        import pygame

        pygame.font.init()
        problem = SimProblem()
        incoming = problem.add_var("incoming")
        outgoing = [problem.add_var("first"), problem.add_var("second")]
        gateway = prototype.BPMNEventBasedGateway(
            problem, [incoming], outgoing, "choice", lambda c: [SimToken(c), None]
        )
        surface = pygame.Surface((300, 300))
        radii = []
        for size in (50, 100):
            node = gateway.get_visualisation()
            node.set_pos((150, 150))
            node._width = node._height = size
            node._half_width = node._half_height = size / 2
            with patch.object(pygame.draw, "ellipse", wraps=pygame.draw.ellipse) as rings, \
                 patch.object(pygame.draw, "polygon", wraps=pygame.draw.polygon) as polygons, \
                 patch.object(pygame.draw, "line", wraps=pygame.draw.line) as lines:
                node.draw(surface)
            self.assertEqual(rings.call_count, 2)
            self.assertEqual(polygons.call_count, 3)  # diamond fill, outline, and pentagon
            self.assertEqual(lines.call_count, 0)
            for call in rings.call_args_list:
                rect = pygame.Rect(call.args[2])
                self.assertEqual(rect.center, (150, 150))
                self.assertEqual(call.args[3], prototype.vis.LINE_WIDTH)
            self.assertEqual(polygons.call_args_list[2].args[3], prototype.vis.LINE_WIDTH)
            points = polygons.call_args_list[2].args[2]
            self.assertEqual(len(points), 5)
            inner_radius = rings.call_args_list[1].args[2][2] // 2
            for x, y in points:
                self.assertLess(math.hypot(x - 150, y - 150), inner_radius)
            radii.append(rings.call_args_list[0].args[2][2] // 2)

            marker = pygame.Surface((300, 300))
            marker.fill(prototype.vis.TUE_LIGHTBLUE)
            node.draw_marker(marker, 150 - size // 2, 150 - size // 2)
            xs, ys = zip(*[(x, y) for x in range(150 - size, 150 + size)
                           for y in range(150 - size, 150 + size)
                           if marker.get_at((x, y))[:3] == prototype.vis.TUE_BLUE])
            self.assertEqual((min(xs) + max(xs), min(ys) + max(ys)), (300, 300))
        self.assertAlmostEqual(radii[1] / radii[0], 2, delta=0.1)

    def test_add_svar(self):
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        b = test_problem.add_var("b")
        self.assertEqual(len(test_problem.places), 2, "added 2 places")
        self.assertIn(a, test_problem.places, "a is in places")
        self.assertEqual(test_problem.id2node["a"], a, "a is stored by name")

    def test_put(self):
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        b = test_problem.add_var("b")
        a.put(1)
        a.put(1, 1)
        a.put("a")
        a.put("a")
        b.put(1)

        self.assertEqual(len(a.marking), 4, "added 4 tokens to a")
        self.assertEqual(a.marking[3], SimToken(1, 1), "last token is 1@1")
        self.assertEqual(a.marking.count(SimToken(1, 1)), 1, "added 1 token with value 1 at time 1 to a")
        self.assertEqual(a.marking.count(SimToken(1, 0)), 1, "added 1 token with value 1 at time 0 to a")
        self.assertEqual(a.marking.count(SimToken("a", 0)), 2, "added 1 token with value a at time 0 to a")
        self.assertEqual(len(b.marking), 1, "added 1 token to b")
        self.assertEqual(b.marking, [SimToken(1)], "token is 1@0")

    def test_remove(self):
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        a.put(1)
        a.put(1, 1)
        a.put(1, 2)
        a.put("a")
        a.put("a")
        a.put("a", 1)
        a.remove_token(SimToken(1, 1))
        a.remove_token(SimToken("a"))

        self.assertEqual(len(a.marking), 4, "4 tokens left on a")
        self.assertEqual(a.marking[3], SimToken(1, 2), "last token is 1@2")
        self.assertEqual(a.marking[2], SimToken("a", 1), "before-last token is a@1")
        self.assertEqual(a.marking.count(SimToken(1, 0)), 1, "1 token with value 1 at time 0")
        self.assertEqual(a.marking.count(SimToken(1, 2)), 1, "1 token with value 1 at time 2")
        self.assertEqual(a.marking.count(SimToken("a", 0)), 1, "1 token with value a at time 0")
        self.assertEqual(a.marking.count(SimToken("a", 1)), 1, "1 token with value a at time 1")

    def test_add_stransition(self):
        def test_behavior(d, e):
            return [SimToken(1, 0)]

        def test_constraint(d, e):
            return True

        test_problem = SimProblem()
        a = test_problem.add_var("a")
        b = test_problem.add_var("b")
        c = test_problem.add_var("c")
        ta = test_problem.add_event([a, b], [c], test_behavior, guard=test_constraint)
        tb = test_problem.add_event([a, b], [c], lambda d, e: [SimToken(1, 0)], name="tb", guard=test_constraint)

        self.assertEqual(len(test_problem.events), 2, "added 2 transitions")
        self.assertIn(ta, test_problem.events, "test_behavior is in transitions")
        self.assertEqual(test_problem.id2node["test_behavior"], ta, "test_behavior is stored by name")
        self.assertEqual(test_problem.id2node["tb"], tb, "tb is stored by name")
        self.assertEqual(len(ta.incoming), 2, "added 2 incoming to ta")
        self.assertEqual(ta.incoming[0], a, "first incoming to ta is correct")
        self.assertEqual(ta.incoming[1], b, "second incoming to ta is correct")
        self.assertEqual(len(ta.outgoing), 1, "added 1 outgoing to ta")
        self.assertEqual(ta.outgoing[0], c, "outgoing of ta is correct")
        self.assertEqual(ta.behavior, test_behavior, "behavior of ta is correct")
        self.assertEqual(ta.guard, test_constraint, "constraint of ta is correct")

    def test_transition_exceptions(self):
        # if a transition function has an incorrect number of parameters, an exception is raised.
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        b = test_problem.add_var("b")
        with self.assertRaises(Exception):
            test_problem.add_event([a, b], [], lambda c: 1)

    def test_transition_bindings_guard(self):
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        a.put("a1")
        a.put("a2")
        b = test_problem.add_var("b")
        b.put("a1")
        b.put("a2")
        ta = test_problem.add_event([a, b], [], lambda c, d: [], name="ta", guard=lambda c, d: c == d)
        self.assertEqual(test_problem.bindings(), [([(a, SimToken("a1", 0)), (b, SimToken("a1", 0))], 0, ta)], "correct token combinations")

    def test_bindings_timing(self):
        # starting at time 0, with four possible token combinations a1, b1; a1, b2; a2, b1; a2, b2
        # no token combination is possible at time 0, because neither a1 nor a2 is available at time 0
        # the earliest possible time is 1, this should then become the enabling time of the transition
        # at time 1, only a2 is available, so only the combinations a2, b1 and a2, b2 are possible
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        a.put("a1", 2)
        a.put("a2", 1)
        b = test_problem.add_var("b")
        b.put("b1", 0)
        b.put("b2", 1)
        ta = test_problem.add_event([a, b], [], lambda c, d: [], name="ta")
        self.assertEqual(test_problem.bindings(), [([(a, SimToken("a2", 1)), (b, SimToken("b1", 0))], 1, ta)], "correct token combinations")

    def test_bindings_timing_complex(self):
        # just for completeness, a more complex example with 3 places
        # earliest time is 5 because of c1, at this time there are four possible combinations: a1, b1, c1; a1, b2, c1; a2, b1, c1; a2, b2, c1
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        a.put("a1", 1)
        a.put("a2", 2)
        b = test_problem.add_var("b")
        b.put("b2", 4)
        b.put("b1", 3)
        c = test_problem.add_var("c")
        c.put("c1", 5)
        c.put("c2", 6)
        ta = test_problem.add_event([a, b, c], [], lambda d, e, f: [], name="ta")            
        self.assertEqual(test_problem.bindings(), [([(a, SimToken("a1", 1)), (b, SimToken("b1", 3)), (c, SimToken("c1", 5))], 5, ta)])
        
    def test_fire_result(self):
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        a.put(1, 1)
        b = test_problem.add_var("b")
        b.put(2, 1)
        e = test_problem.add_var("e")
        ta = test_problem.add_event([a, b], [e], lambda c, d: [SimToken(c + d)], name="ta")
        self.assertEqual(test_problem.bindings(), [([(a, SimToken(1, 1)), (b, SimToken(2, 1))], 1, ta)], "correct token combinations")
        test_problem.fire(test_problem.bindings()[0])
        self.assertEqual(len(a.marking), 0, "fire consumes tokens")
        self.assertEqual(len(b.marking), 0, "fire consumes tokens")
        self.assertEqual(e.marking.count(SimToken(3, 1)), 1, "fire produces token")

    def test_fire_delay_function(self):
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        a.put(1, 1)
        b = test_problem.add_var("b")
        b.put(2, 1)
        e = test_problem.add_var("e")
        test_problem.add_event([a, b], [e], lambda c, d: [SimToken(c + d, delay=1)], name="ta")
        test_problem.fire(test_problem.bindings()[0])
        self.assertEqual(e.marking.count(SimToken(3, 2)), 1, "fire produces token with delay")

    def test_fire_delay_list(self):
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        a.put(1, 1)
        b = test_problem.add_var("b")
        b.put(2, 1)
        e = test_problem.add_var("e")
        test_problem.add_event([a, b], [e], lambda c, d: [SimToken(c + d, delay=2)], name="ta")
        test_problem.fire(test_problem.bindings()[0])
        self.assertEqual(e.marking.count(SimToken(3, 3)), 1, "fire produces token with delay")

    def test_binding_order(self):
        test_problem = SimProblem()
        test_problem.clock = 4
        a = test_problem.add_var("a")
        a.put("b", 3)
        a.put("d", 1)
        a.put("c", 2)
        a.put("a", 4)
        b = test_problem.add_var("b")
        b.put("b", 3)
        b.put("a", 4)
        b.put("d", 1)
        b.put("c", 2)
        test_problem.add_event([a, b], [], lambda c, d: [], name="ta")
        test_problem.clock = 4
        bindings = test_problem.bindings()
        # for two tokens that have the same time for place b, the first token on a must always have time <= the second token
        # for two tokens that have the same time for place a, the first token on b must always have time <= the second token
        for time in range(1, 5):
            for i in range(len(bindings)):
                for j in range(i+1, len(bindings)):
                    if bindings[i][0][1][1].time == time and bindings[j][0][1][1].time == time:
                        self.assertLessEqual(bindings[i][0][0][1].time, bindings[j][0][0][1].time, "two bindings with index i, j, i < j, with the same time for b, must have binding[i] time for a <=  binding[j] time for a")
                    if bindings[i][0][0][1].time == time and bindings[j][0][0][1].time == time:
                        self.assertLessEqual(bindings[i][0][1][1].time, bindings[j][0][1][1].time, "two bindings with index i, j, i < j, with the same time for a, must have binding[i] time for b <=  binding[j] time for b")

    def test_binding_time_earlier_token(self):
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        a.put("a1", 3)
        a.put("a2", 2)
        test_problem.add_event([a], [], lambda _: [], name="ta")
        test_problem.clock = 4
        bindings = test_problem.bindings()
        for binding in bindings:
            self.assertEqual(binding[1], test_problem.clock, "the enabling time of a binding must be equal to the current clock time")
        # the binding time must be at the current clock, because things cannot happen in the past
        self.assertEqual(bindings[0][1], test_problem.clock, "the enabling time of a binding must be equal to the current clock time")
        test_problem.fire(bindings[0])
        self.assertEqual(test_problem.clock, 4, "firing a binding does not change the clock time")

    def test_binding_time_later_token(self):
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        a.put("a1", 5)
        a.put("a2", 6)
        test_problem.add_event([a], [], lambda _: [], name="ta")
        test_problem.clock = 4
        bindings = test_problem.bindings()
        self.assertEqual(len(bindings), 1, "only one binding is possible, which is the one that happens at soon as possible after the current time")
        self.assertEqual(test_problem.clock, 5, "since a binding can only be enabled if the clock time changes, the clock time is now 5")
        self.assertEqual(bindings[0][1], test_problem.clock, "the enabling time of a binding must be equal to the current clock time")

    def test_binding_time_guarded_token(self):
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        a.put("a1", 3)
        a.put("a2", 2)
        self.assertEqual(a.marking[0].value, "a2", "a2 is earlier than a1")
        test_problem.add_event([a], [], lambda _: [], name="ta", guard=lambda x: x == "a1")
        test_problem.clock = 4
        bindings = test_problem.bindings()
        self.assertEqual(len(bindings), 1, "only one binding is possible, which is the one that satisfies the guard")
        # it is the binding with a1 (even though a2 is earlier), because a1 is the only one that satisfies the guard
        self.assertEqual(bindings[0][0][0][1].value, "a1", "the only binding is the one with a1")
        # the clock must still be 4
        self.assertEqual(test_problem.clock, 4, "the clock time is still 4")
        # the enabling time of the binding is 4, because a1 is available at time 3, and the clock is at time 4
        self.assertEqual(bindings[0][1], test_problem.clock, "the enabling time of a binding must be equal to the current clock time")        
        test_problem.fire(bindings[0])
        self.assertEqual(test_problem.clock, 4, "firing a binding does not change the clock time")
    
    def test_binding_time_prioritized_token(self):
        test_problem = SimProblem()
        a = test_problem.add_var("a", priority=lambda x: int(x.value[1]))
        a.put("a1", 3)
        a.put("a2", 2)
        self.assertEqual(a.marking[0].value, "a1", "a1 has priority over a2")
        self.assertEqual(a.marking[1].value, "a2", "a1 has priority over a2")
        test_problem.add_event([a], [], lambda _: [], name="ta")
        test_problem.clock = 4
        bindings = test_problem.bindings()
        binding = test_problem.binding_priority(bindings)
        self.assertEqual(binding[0][0][1].value, "a1", "the binding with a1 has priority and must therefore be selected, even if it has a later time")
        self.assertEqual(test_problem.clock, 4, "the clock time is still 4")
        self.assertEqual(binding[1], test_problem.clock, "the enabling time of a binding must be equal to the current clock time")
        test_problem.fire(binding)
        self.assertEqual(test_problem.clock, 4, "firing a binding does not change the clock time")

    def test_binding_time_later_token_guarded(self):
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        a.put("a1", 7)
        a.put("a2", 6)
        self.assertEqual(a.marking[0].value, "a2", "a2 is earlier than a1")
        test_problem.add_event([a], [], lambda _: [], name="ta", guard=lambda x: x == "a1")
        test_problem.clock = 4
        bindings = test_problem.bindings()
        self.assertEqual(len(bindings), 1, "only one binding is possible, which is the one that satisfies the guard")
        # it is the binding with a1 (even though a2 is earlier), because a1 is the only one that satisfies the guard
        self.assertEqual(bindings[0][0][0][1].value, "a1", "the only binding is the one with a1")
        # the clock must now be 7, because a1 is only available at time 7
        self.assertEqual(test_problem.clock, 7, "the clock time is now 7")
        # the enabling time of the binding is 7, because a1 is available at time 7, and the clock is at time 7
        self.assertEqual(bindings[0][1], test_problem.clock, "the enabling time of a binding must be equal to the current clock time")
        test_problem.fire(bindings[0])
        self.assertEqual(test_problem.clock, 7, "firing a binding does not change the clock time")

    def test_binding_time_later_token_guarded_between_events(self):
        test_problem = SimProblem()

        a = test_problem.add_var("a")
        a.put("a1", 7)
        a.put("a2", 6)

        b = test_problem.add_var("b")
        b.put("b1", 7)
        b.put("b2", 3)
        b.put("b3", 6)

        self.assertEqual(
            a.marking[0].value, 
            "a2", 
            "a2 is earlier than a1"
        )
        self.assertEqual(
            b.marking[0].value, 
            "b2", 
            "b2 is the earliest"
        )
        test_problem.add_event(
            [a], [], 
            lambda _: [], 
            name="ta", guard=lambda x: x == "a1"
        )
        test_problem.add_event(
            [b], [], 
            lambda _: [], 
            name="tb", guard=lambda x: x == "b1" or x =="b2"
        )
        test_problem.clock = 4

        bindings = test_problem.bindings()
        self.assertEqual(len(bindings), 
            1, "only one binding is possible, which is the b2")
        # it is the binding with b2 as it is ealier than the clock and allowed
        # by the guard
        self.assertEqual(
            bindings[0][0][0][1].value, 
            "b2", 
            "the only binding is the one with b2"
        )
        # the clock must now be 4, because b2 before the clock
        self.assertEqual(test_problem.clock, 4, "the clock time is now 4")
        # the enabling time of the binding is 4, because b2 is available at 
        # time 3, and the clock is at time 4, thus the clock must be used
        self.assertEqual(
            bindings[0][1], 
            test_problem.clock, 
            "the enabling time of a binding must be equal to the current clock time"
        )
        test_problem.fire(bindings[0])
        self.assertEqual(
            test_problem.clock, 
            4, 
            "firing a binding does not change the clock time"
        )

        bindings = test_problem.bindings()
        self.assertEqual(len(bindings), 
            2, "two bindings are possible, one from e1 and e2 (a1, b1)")
        self.assertEqual(
            bindings[0][0][0][1].value, 
            "a1", 
            "the first binding is a1"
        )
        self.assertEqual(
            bindings[1][0][0][1].value, 
            "b1", 
            "the second binding is b1"
        )

        # the clock must now be 7, because both a1 and b1 are timed at 7
        self.assertEqual(test_problem.clock, 7, "the clock time must now be 7")
        self.assertEqual(
            bindings[0][1], 
            test_problem.clock, 
            "the enabling time of a binding must be equal to the current clock time"
        )
        self.assertEqual(
            bindings[1][1], 
            test_problem.clock, 
            "the enabling time of a binding must be equal to the current clock time"
        )
        test_problem.fire(bindings[0])
        self.assertEqual(
            test_problem.clock, 
            7, 
            "firing a binding does not change the clock time"
        )

        bindings = test_problem.bindings()
        self.assertEqual(len(bindings), 
            1, "only one binding is possible, b1")
        self.assertEqual(
            bindings[0][0][0][1].value, 
            "b1", 
            "the binding is b1"
        )
         # the clock must now be 7, because both a1 and b1 are timed at 7
        self.assertEqual(test_problem.clock, 7, "the clock time must now be 7")
        self.assertEqual(
            bindings[0][1], 
            test_problem.clock, 
            "the enabling time of a binding must be equal to the current clock time"
        )
        test_problem.fire(bindings[0])
        self.assertEqual(
            test_problem.clock, 
            7, 
            "firing a binding does not change the clock time"
        )

        bindings = test_problem.bindings()
        self.assertEqual(len(bindings), 
            0, "the problem shoud be deadlocked")


class TestSimVarQueue(unittest.TestCase):

    def test_simvarqueue_creation(self):
        # tests that a queue is created for a variable
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        self.assertIsInstance(a.queue, SimVarQueue, "counter is created")

    def test_simvarqueue_exception(self):
        # tests that a variable is not created for an id that ends with .queue
        test_problem = SimProblem()
        with self.assertRaises(Exception):
            test_problem.var("a.queue")
       
    def test_simvarqueue_add_token(self):
        # tests if putting a token is visible in the queue
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        a.put(1)
        self.assertEqual(len(a.queue.marking), 1, "The queue var only has one token")
        self.assertEqual(a.queue.marking[0].value, [SimToken(1)], "The queue holds one token with value 1")

    def test_simvarqueue_add_token_2(self):
        # tests if putting an additional token is visible in the queue
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        a.put(1)
        a.put(1)
        self.assertEqual(len(a.queue.marking), 1, "The queue var only has one token")
        self.assertEqual(a.queue.marking[0].value, [SimToken(1), SimToken(1)], "The queue holds one token with value 1")

    def test_simvarqueue_time(self):
        # tests if putting a token changes the time of the queue
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        a.put(1,1)
        self.assertEqual(a.queue.marking[0].time, 0, "Time is always 0")
        a.put(1,2)
        self.assertEqual(a.queue.marking[0].time, 0, "Time is always 0")
        a.put(1,1)
        self.assertEqual(a.queue.marking[0].time, 0, "Time is always 0")

    def test_simvarqueue_add_token_function(self):
        # tests if the add_token function works
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        a.add_token(SimToken(1,1))
        self.assertEqual(a.queue.marking[0].value, [SimToken(1,1)], "Tokens are put in the queue in the correct order")
        self.assertEqual(a.queue.marking[0].time, 0, "Time is always 0")
        a.add_token(SimToken(1,2))
        self.assertEqual(a.queue.marking[0].value, [SimToken(1,1), SimToken(1,2)], "Tokens are put in the queue in the correct order")
        self.assertEqual(a.queue.marking[0].time, 0, "Time is always 0")
        a.add_token(SimToken(1,1))
        self.assertEqual(a.queue.marking[0].value, [SimToken(1,1), SimToken(1,1), SimToken(1,2)], "Tokens are put in the queue in the correct order")
        self.assertEqual(a.queue.marking[0].time, 0, "Time is always 0")

    def test_simvarqueue_remove_token_function(self):
        # tests if the remove_token function works
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        a.add_token(SimToken(1,1))
        a.add_token(SimToken(1,2))
        a.add_token(SimToken(1,1))
        a.remove_token(SimToken(1,1))
        self.assertEqual(a.queue.marking[0].value, [SimToken(1,1), SimToken(1,2)], "Tokens are put in the queue in the correct order")
        self.assertEqual(a.queue.marking[0].time, 0, "Time is always 0")
        a.remove_token(SimToken(1,2))
        self.assertEqual(a.queue.marking[0].value, [SimToken(1,1)], "Tokens are put in the queue in the correct order")
        self.assertEqual(a.queue.marking[0].time, 0, "Time is always 0")

    def test_simvarqueue_add_remove_through_firing(self):
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        to_add = test_problem.add_var("to_add")
        to_remove = test_problem.add_var("to_remove")        
        test_problem.add_event([to_add], [a], lambda x: [SimToken(x)], name="add")
        test_problem.add_event([to_remove, a], [], lambda x, y: [], name="remove", guard = lambda x, y: x == y)

        to_add.put(1, 1)
        test_problem.fire(test_problem.bindings()[0])
        self.assertEqual(a.queue.marking[0].value, [SimToken(1,1)], "Tokens are put in the queue in the correct order")
        self.assertEqual(a.queue.marking[0].time, 0, "Time is always 0")

        to_add.put(2, 2)
        test_problem.fire(test_problem.bindings()[0])
        self.assertEqual(a.queue.marking[0].value, [SimToken(1,1), SimToken(2,2)], "Tokens are put in the queue in the correct order")
        self.assertEqual(a.queue.marking[0].time, 0, "Time is always 0")

        to_add.put(2, 2)
        test_problem.fire(test_problem.bindings()[0])
        self.assertEqual(a.queue.marking[0].value, [SimToken(1,1), SimToken(2,2), SimToken(2,2)], "Tokens are put in the queue in the correct order")
        self.assertEqual(a.queue.marking[0].time, 0, "Time is always 0")

        to_remove.put(1)
        test_problem.fire(test_problem.bindings()[0])
        self.assertEqual(a.queue.marking[0].value, [SimToken(2,2), SimToken(2,2)], "Tokens are put in the queue in the correct order")
        self.assertEqual(a.queue.marking[0].time, 0, "Time is always 0")

        to_remove.put(2)
        test_problem.fire(test_problem.bindings()[0])
        self.assertEqual(a.queue.marking[0].value, [SimToken(2,2)], "Tokens are put in the queue in the correct order")
        self.assertEqual(a.queue.marking[0].time, 0, "Time is always 0")

        to_remove.put(2)
        test_problem.fire(test_problem.bindings()[0])
        self.assertEqual(a.queue.marking[0].value, [], "Tokens are put in the queue in the correct order")
        self.assertEqual(a.queue.marking[0].time, 0, "Time is always 0")

    def test_simvarqueue_can_get_from_queue(self):
        # tests if we can get an item from the queue
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        a.put(1,1)
        a.put(2,2)

        result = test_problem.add_var("result")

        # a queue manipulation event gets a queue.
        # the first token in the queue is put in the result variable.
        # Note that we should only put the value of the token back, not the time, because that will be interpreted as a delay.
        test_problem.add_event([a.queue], [result], name="get_queue", behavior=lambda q: [SimToken(q[0].value)])
        test_problem.fire(test_problem.bindings()[0])
        # the transition fires at the time of the queue, which is 0
        self.assertEqual(result.marking, [SimToken(1,0)], "Token value is obtained from the queue.")

    def test_simvarqueue_can_put_queue_back(self):
        # tests if we can get an item from the queue
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        a.put(1,1)
        a.put(2,2)
        a.put(2,3)

        test_problem.add_event([a.queue], [a.queue], name="put_queue", behavior=lambda q: [q[1:]])
        test_problem.fire(test_problem.bindings()[0])
        self.assertEqual(a.marking, [SimToken(2,2), SimToken(2,3)], "The manipulated queue is put back.")

    def test_simvarqueue_can_put_guard_on_queue(self):
        # tests if we can get an item from the queue
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        a.put(1,1)
        a.put(2,2)
        a.put(2,3)

        test_problem.add_event([a.queue], [a.queue], name="put_queue", behavior=lambda q: [[]], guard=lambda q: len(q) > 0)
        test_problem.fire(test_problem.bindings()[0])
        self.assertEqual(a.marking, [], "The manipulated queue is put back.")
        self.assertEqual(len(test_problem.bindings()), 0, "An empty queue does not fire.")


class TestGlobalEvent(unittest.TestCase):

    def test_global_event_too_few_parameters(self):
        # adding a global event with a behavior function that has fewer parameters than required should raise an exception
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        a.put(1)
        # the behavior function must take exactly 1 parameter (state)
        # here we provide 0 parameters
        with self.assertRaises(TypeError) as context:
            test_problem.add_global_event(behavior=lambda: [], guard=lambda state: True, name="test_event")
        self.assertIn("behavior function must have exactly one parameter", str(context.exception))

    def test_global_event_too_many_parameters(self):
        # adding a global event with a behavior function that has more parameters than required should raise an exception
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        a.put(1)
        # the behavior function must take exactly 1 parameter (state)
        # here we provide 2 parameters
        with self.assertRaises(TypeError) as context:
            test_problem.add_global_event(behavior=lambda x, y: [], guard=lambda state: True, name="test_event")
        self.assertIn("behavior function must have exactly one parameter", str(context.exception))

    def test_global_event_access_state(self):
        # the behavior function should have access to the state
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        a.put("test_value")
        b = test_problem.add_var("b")
        
        # track what the behavior function received
        received_state = []
        
        def test_behavior(state):
            received_state.append(state)
            return []
        
        test_problem.add_global_event(behavior=test_behavior, guard=lambda state: True, name="test_event")
        test_problem.fire(test_problem.bindings()[0])
        
        # verify the behavior function was called and received a state accessor
        self.assertEqual(len(received_state), 1, "behavior function should be called once")
        self.assertIsNotNone(received_state[0], "behavior function should receive state")

    def test_global_event_state_access_all_variables(self):
        # the state should have access to all variables in the problem
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        a.put("value_a")
        b = test_problem.add_var("b")
        b.put("value_b")
        c = test_problem.add_var("c")
        c.put("value_c")
        
        accessed_variables = {}
        
        def test_behavior(state):
            # access all variables through state
            accessed_variables["a"] = state.a
            accessed_variables["b"] = state.b
            accessed_variables["c"] = state.c
            return []
        
        test_problem.add_global_event(behavior=test_behavior, guard=lambda state: True, name="test_event")
        test_problem.fire(test_problem.bindings()[0])
        
        # verify all variables were accessible
        self.assertIn("a", accessed_variables, "state should have access to variable a")
        self.assertIn("b", accessed_variables, "state should have access to variable b")
        self.assertIn("c", accessed_variables, "state should have access to variable c")

    def test_global_event_state_has_expected_marking(self):
        # the variables should have the expected marking
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        a.put("trigger")
        b = test_problem.add_var("b")
        b.put("b1", 1)
        b.put("b2", 2)
        c = test_problem.add_var("c")
        c.put("c1", 3)
        
        accessed_markings = {}
        
        def test_behavior(state):
            accessed_markings["b"] = list(state.b)
            accessed_markings["c"] = list(state.c)
            return []
        
        test_problem.add_global_event(behavior=test_behavior, guard=lambda state: True, name="test_event")
        test_problem.fire(test_problem.bindings()[0])
        
        # verify the markings have the expected values
        self.assertEqual(len(accessed_markings["b"]), 2, "b should have 2 tokens")
        self.assertEqual(accessed_markings["b"][0].value, "b1", "first token in b should be b1")
        self.assertEqual(accessed_markings["b"][1].value, "b2", "second token in b should be b2")
        self.assertEqual(len(accessed_markings["c"]), 1, "c should have 1 token")
        self.assertEqual(accessed_markings["c"][0].value, "c1", "token in c should be c1")

    def test_global_event_must_return_empty_list(self):
        # when the behavior returns something other than [], an exception should be produced
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        a.put(1)
        
        # test returning a non-list value
        test_problem.add_global_event(behavior=lambda state: None, guard=lambda state: True, name="test_event_none")
        with self.assertRaises(TypeError) as context:
            test_problem.fire(test_problem.bindings()[0])
        self.assertIn("does not generate a list", str(context.exception))
        
        # reset
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        a.put(1)
        
        # test returning a non-empty list
        test_problem.add_global_event(behavior=lambda state: [SimToken(1)], guard=lambda state: True, name="test_event_nonempty")
        with self.assertRaises(TypeError) as context:
            test_problem.fire(test_problem.bindings()[0])
        self.assertIn("does not generate as many values as there are output variables", str(context.exception))

    def test_global_event_cannot_add_non_simtoken(self):
        # when the behavior adds something other than SimTokens to a state variable, an exception should be produced
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        a.put(1)
        b = test_problem.add_var("b")
        
        def test_behavior(state):
            # try to add a non-SimToken to the marking
            state.b.add("invalid_value")
            return []
        
        test_problem.add_global_event(behavior=test_behavior, guard=lambda state: True, name="test_event")
        with self.assertRaises(TypeError) as context:
            test_problem.fire(test_problem.bindings()[0])
        self.assertIn("SimToken", str(context.exception))

    def test_global_event_cannot_set_non_marking(self):
        # when the behavior sets one of the variables to something other than a Marking, an exception should be produced
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        a.put(1)
        b = test_problem.add_var("b")
        
        def test_behavior(state):
            # try to set a variable to something other than a Marking
            state.b = [SimToken(1)]  # this is a list, not a Marking
            return []
        
        test_problem.add_global_event(behavior=test_behavior, guard=lambda state: True, name="test_event")
        with self.assertRaises(TypeError) as context:
            test_problem.fire(test_problem.bindings()[0])
        self.assertIn("Marking", str(context.exception))


class TestStateAccess(unittest.TestCase):

    def test_access_state_behavior_too_few_parameters(self):
        # when state_access=True, behavior function must have 1 more parameter than the number of inflow variables
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        a.put(1)
        b = test_problem.add_var("b")
        b.put(2)
        c = test_problem.add_var("c")
        
        # with 2 inflow variables and state_access=True, behavior must take 3 parameters (state, a, b)
        # here we provide only 2 parameters
        with self.assertRaises(TypeError) as context:
            test_problem.add_event([a, b], [c], lambda state, x: [SimToken(x)], name="test_event", state_access=True)
        self.assertIn("behavior function must have exactly", str(context.exception))
        self.assertIn("but has 2", str(context.exception))

    def test_access_state_behavior_too_many_parameters(self):
        # when state_access=True, behavior function must have 1 more parameter than the number of inflow variables
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        a.put(1)
        b = test_problem.add_var("b")
        b.put(2)
        c = test_problem.add_var("c")
        
        # with 2 inflow variables and state_access=True, behavior must take 3 parameters (state, a, b)
        # here we provide 4 parameters
        with self.assertRaises(TypeError) as context:
            test_problem.add_event([a, b], [c], lambda state, x, y, z: [SimToken(x)], name="test_event", state_access=True)
        self.assertIn("behavior function must have exactly", str(context.exception))
        self.assertIn("but has 4", str(context.exception))

    def test_access_state_guard_too_few_parameters(self):
        # when state_access=True, guard function must have 1 more parameter than the number of inflow variables
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        a.put(1)
        b = test_problem.add_var("b")
        b.put(2)
        c = test_problem.add_var("c")
        
        # with 2 inflow variables and state_access=True, guard must take 3 parameters (state, a, b)
        # here we provide only 2 parameters
        with self.assertRaises(TypeError) as context:
            test_problem.add_event([a, b], [c], lambda state, x, y: [SimToken(x + y)], 
                                 guard=lambda state, x: x > 0, name="test_event", state_access=True)
        self.assertIn("guard function must have exactly", str(context.exception))
        self.assertIn("but has 2", str(context.exception))

    def test_access_state_guard_too_many_parameters(self):
        # when state_access=True, guard function must have 1 more parameter than the number of inflow variables
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        a.put(1)
        b = test_problem.add_var("b")
        b.put(2)
        c = test_problem.add_var("c")
        
        # with 2 inflow variables and state_access=True, guard must take 3 parameters (state, a, b)
        # here we provide 4 parameters
        with self.assertRaises(TypeError) as context:
            test_problem.add_event([a, b], [c], lambda state, x, y: [SimToken(x + y)], 
                                 guard=lambda state, x, y, z: x > 0, name="test_event", state_access=True)
        self.assertIn("guard function must have exactly", str(context.exception))
        self.assertIn("but has 4", str(context.exception))

    def test_access_state_behavior_has_state_access(self):
        # the behavior function should receive state as the first parameter
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        a.put(10)
        b = test_problem.add_var("b")
        b.put(20)
        c = test_problem.add_var("c")
        c.put(5)
        result = test_problem.add_var("result")
        
        # track what the behavior function received
        received_state = []
        
        def test_behavior(state, x, y):
            # access state and store information
            received_state.append({
                'state': state,
                'c_marking': list(state.c),
                'x': x,
                'y': y
            })
            # use state to access variable c
            c_value = list(state.c)[0].value
            return [SimToken(x + y + c_value)]
        
        test_problem.add_event([a, b], [result], test_behavior, name="test_event", state_access=True)
        test_problem.fire(test_problem.bindings()[0])
        
        # verify the behavior function was called with state
        self.assertEqual(len(received_state), 1, "behavior function should be called once")
        self.assertIsNotNone(received_state[0]['state'], "behavior function should receive state")
        self.assertEqual(received_state[0]['x'], 10, "second parameter should be value from a")
        self.assertEqual(received_state[0]['y'], 20, "third parameter should be value from b")
        self.assertEqual(received_state[0]['c_marking'][0].value, 5, "state should allow access to other variables")
        # verify the result uses state
        self.assertEqual(result.marking[0].value, 35, "result should be 10 + 20 + 5")

    def test_access_state_guard_has_state_access(self):
        # the guard function should receive state as the first parameter
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        a.put(10)
        a.put(5)
        b = test_problem.add_var("b")
        b.put(3)
        c = test_problem.add_var("c")
        c.put(100)
        result = test_problem.add_var("result")
        
        # track what the guard function received
        guard_calls = []
        
        def test_guard(state, x, y):
            # access state to get threshold from variable c
            threshold = list(state.c)[0].value
            guard_calls.append({
                'x': x,
                'y': y,
                'threshold': threshold,
                'result': x * y < threshold
            })
            return x * y < threshold
        
        def test_behavior(state, x, y):
            return [SimToken(x * y)]
        
        test_problem.add_event([a, b], [result], test_behavior, guard=test_guard, name="test_event", state_access=True)
        bindings = test_problem.bindings()
        
        # with threshold of 100, only 10*3=30 and 5*3=15 should pass (both pass)
        # but only the first binding should be returned
        self.assertEqual(len(bindings), 1, "only one binding should be enabled")
        
        test_problem.fire(bindings[0])
        
        # verify the guard was called and had access to state
        self.assertGreater(len(guard_calls), 0, "guard should be called at least once")
        self.assertEqual(guard_calls[0]['threshold'], 100, "guard should access threshold from state")
        self.assertTrue(guard_calls[0]['result'], "guard should return True for valid binding")

    def test_access_state_behavior_without_guard(self):
        # behavior should work with access_state=True even when there's no guard
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        a.put(7)
        b = test_problem.add_var("b")
        b.put(3)
        multiplier = test_problem.add_var("multiplier")
        multiplier.put(10)
        result = test_problem.add_var("result")
        
        def test_behavior(state, x, y):
            # access multiplier from state
            mult = list(state.multiplier)[0].value
            return [SimToken(x * y * mult)]
        
        # no guard provided
        test_problem.add_event([a, b], [result], test_behavior, name="test_event", state_access=True)
        bindings = test_problem.bindings()
        
        self.assertEqual(len(bindings), 1, "one binding should be enabled")
        
        test_problem.fire(bindings[0])
        
        # verify the result
        self.assertEqual(len(result.marking), 1, "result should have one token")
        self.assertEqual(result.marking[0].value, 210, "result should be 7 * 3 * 10")

    def test_access_state_single_inflow(self):
        # test with a single inflow variable
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        a.put(5)
        offset = test_problem.add_var("offset")
        offset.put(100)
        result = test_problem.add_var("result")
        
        def test_behavior(state, x):
            # with state_access=True and 1 inflow, behavior takes 2 parameters
            off = list(state.offset)[0].value
            return [SimToken(x + off)]
        
        test_problem.add_event([a], [result], test_behavior, name="test_event", state_access=True)
        test_problem.fire(test_problem.bindings()[0])
        
        self.assertEqual(result.marking[0].value, 105, "result should be 5 + 100")


class TestTimeVariable(unittest.TestCase):

    def test_available(self):
        test_problem = SimProblem()

        time_var = test_problem.var("time")

        self.assertEqual(time_var.marking, [SimToken(0)], "There is one token with value 0")

    def test_updating(self):
        # tests if firing updates the time
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        a.put(1, 2)
        test_problem.add_event([a], [], lambda x: [], name="ta")
        test_problem.fire(test_problem.bindings()[0])

        time_var = test_problem.var("time")

        self.assertEqual(time_var.marking, [SimToken(2)], "There is one token with value 2")
    
    def test_time_at_firing(self):
        # tests if the time variable reflects the time at which a transition fires        
        test_problem = SimProblem()
        time_var = test_problem.var("time")
        a = test_problem.add_var("a")
        a.put(1, 2)
        e = test_problem.add_var("e")
        def f(x, t):
            print()
            print(test_problem.clock)
            print()
            return [SimToken(t)]
        test_problem.add_event([a, time_var], [e], f, name="ta")
        binding = test_problem.bindings()[0]
        test_problem.fire(binding)

        self.assertEqual(e.marking[0].value, 2, "The transition fired at time 2, so the time variable had value 2 at the moment of firing.")


class TestPriorities(unittest.TestCase):

    def test_basic_time_driven_prio(self):
        # this is a version of the test_bindings_timing test, but just double checking that the priority function returns the correct binding.
        # we have one place a with time-driven priority (lowest time first) with tokens with times 1, 2, 3, ... (in the place in random order)
        # and one place b without priority (random) with times 3, 6, 9 (in the place in random order)
        # current time is 0, so earliest possible time is 3
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        a.put("a7", 7); a.put("a2", 2); a.put("a9", 9); a.put("a4", 4); a.put("a1", 1); a.put("a6", 6); a.put("a3", 3); a.put("a8", 8); a.put("a5", 5)
        b = test_problem.add_var("b") # the default queue priority is time-driven, lowest time first
        b.put("b9", 9)
        b.put("b6", 6)
        b.put("b3", 3)
        ta = test_problem.add_event([a, b], [], lambda c, d: [], name="ta")
        # on a single queue, the tokens are always in time order
        self.assertEqual(test_problem.bindings(), 
                         [([(a, SimToken("a1", 1)), (b, SimToken("b3", 3))], 3, ta)],
                         "correct token combinations")
        
        # if the SimProblem is set to use priority-based binding, the first binding must be the one with the lowest time
        test_problem.binding_priority = SimProblem.PRIORITY_QUEUE_BINDING
        binding = test_problem.binding_priority(test_problem.bindings())
        self.assertEqual(binding, ([(a, SimToken("a1", 1)), (b, SimToken("b3", 3))], 3, ta), "the binding must be fired for the first item in the queue, which is a1")

    def test_basic_time_driven_prio_multiple_transitions(self):
        # if there are two queues, by default tokens within a single queue are always in time order
        test_problem = SimProblem()
        a = test_problem.add_var("a")
        a.put("a7", 7); a.put("a2", 2); a.put("a9", 9); a.put("a4", 4); a.put("a1", 1); a.put("a6", 6); a.put("a3", 3); a.put("a8", 8); a.put("a5", 5)
        b = test_problem.add_var("b") # the default queue priority is time-driven, lowest time first
        b.put("b9", 9); b.put("b6", 6); b.put("b3", 3)
        ta = test_problem.add_event([a, b], [], lambda c, d: [], name="ta")
        c = test_problem.add_var("c")
        c.put("c7", 7); c.put("c2", 2); c.put("c9", 9); c.put("c4", 4); c.put("c1", 1); c.put("c6", 6); c.put("c3", 3); c.put("c8", 8); c.put("c5", 5)
        d = test_problem.add_var("d") # the default queue priority is time-driven, lowest time first
        d.put("d9", 9); d.put("d6", 6); d.put("d3", 3)
        tb = test_problem.add_event([c, d], [], lambda e, f: [], name="tb")

        # on a single queue, the tokens are always in time order
        self.assertEqual([(binding_vals, binding_time, binding_event) for (binding_vals, binding_time, binding_event) in test_problem.bindings() if binding_event == ta], 
                         [([(a, SimToken("a1", 1)), (b, SimToken("b3", 3))], 3, ta)                         ],
                         "correct token combinations on ta")
        self.assertEqual([(binding_vals, binding_time, binding_event) for (binding_vals, binding_time, binding_event) in test_problem.bindings() if binding_event == tb], 
                         [([(c, SimToken("c1", 1)), (d, SimToken("d3", 3))], 3, tb)
                          ],
                         "correct token combinations on tb")

    def test_basic_time_driven_prio_random_transition(self):
        test_problem = SimProblem(binding_priority=SimProblem.PRIORITY_QUEUE_BINDING)
        a = test_problem.add_var("a")
        a.put("a7", 7); a.put("a2", 2); a.put("a9", 9); a.put("a4", 4); a.put("a1", 1); a.put("a6", 6); a.put("a3", 3); a.put("a8", 8); a.put("a5", 5)
        b = test_problem.add_var("b") # the default queue priority is time-driven, lowest time first
        b.put("b9", 9); b.put("b6", 6); b.put("b3", 3)
        ta = test_problem.add_event([a, b], [], lambda c, d: [], name="ta")
        c = test_problem.add_var("c")
        c.put("c7", 7); c.put("c2", 2); c.put("c9", 9); c.put("c4", 4); c.put("c1", 1); c.put("c6", 6); c.put("c3", 3); c.put("c8", 8); c.put("c5", 5)
        d = test_problem.add_var("d") # the default queue priority is time-driven, lowest time first
        d.put("d9", 9); d.put("d6", 6); d.put("d3", 3)
        tb = test_problem.add_event([c, d], [], lambda e, f: [], name="tb")

        # we do this 20 times to account for randomness
        count_ta = 0
        count_tb = 0
        for _ in range(20):
            binding = test_problem.binding_priority(test_problem.bindings())
            if binding[2] == ta:
                count_ta += 1
                # the binding must be fired for the first item in the queue, which is a1
                self.assertEqual(binding[0], [(a, SimToken("a1", 1)), (b, SimToken("b3", 3))], "the binding must be fired for the first item in the queue, which is a1")
            elif binding[2] == tb:
                count_tb += 1
                # the binding must be fired for the first item in the queue, which is c1
                self.assertEqual(binding[0], [(c, SimToken("c1", 1)), (d, SimToken("d3", 3))], "the binding must be fired for the first item in the queue, which is c1")
            else:
                self.fail("binding must be for either ta or tb")
        # because of randomness, each of the two transitions should be chosen at least once
        self.assertGreater(count_ta, 0, "ta must be chosen at least once, it is possible - though unlikely - that this test fails due to randomness")
        self.assertGreater(count_tb, 0, "tb must be chosen at least once, it is possible - though unlikely - that this test fails due to randomness")

    def test_bpmn_time_driven_prio(self):
        test_problem = SimProblem()

        task1_queue = test_problem.add_var("task1_queue")
        task2_queue = test_problem.add_var("task2_queue")
        done = test_problem.add_var("done")

        resource = test_problem.add_var("resource")
        resource.put("r1")
        resource.put("r2")

        prototype.BPMNStartEvent(test_problem, [], [task1_queue], "", 1)

        prototype.BPMNTask(test_problem, [task2_queue, resource], [done, resource], "task2", lambda c, r: [SimToken((c, r), delay=1.25)])

        prototype.BPMNTask(test_problem, [task1_queue, resource], [task2_queue, resource], "task1", lambda c, r: [SimToken((c, r), delay=1.25)])

        last_completion = None
        completion_count = 0
        while test_problem.clock <= 20:
            bindings = test_problem.bindings()
            (binding, time, event) = test_problem.binding_priority(bindings)
            test_problem.fire((binding, time, event))

            # we check if the tokens in the queues always have time <= the global clock
            # this is an important assumption for the correctness of the simulation
            for token in task1_queue.marking:
                self.assertLessEqual(token.time, test_problem.clock, "tokens in the queues always have time <= the global clock")
            for token in task2_queue.marking:
                self.assertLessEqual(token.time, test_problem.clock, "tokens in the queues always have time <= the global clock")

            # we check if the jobs are completed in the order of their arrival
            #   this must be true, because they are started in the order of their arrival, and the processing time is deterministic
            if event._id == "task2<task:complete>":
                completion_count += 1
                completion = int(binding[0][1].value[0][0])
                if last_completion is not None:
                    self.assertGreaterEqual(completion, last_completion, "jobs are completed in the order of their arrival")
                last_completion = completion
            
        self.assertGreater(completion_count, 8, "there are at least 8 completions")

    def test_priority_driven_prio_before_current_time(self):
        test_problem = SimProblem()

        a = test_problem.add_var("a", priority=lambda token: -token.value)
        a.put(9, 15); a.put(10, 20); a.put(1, 5); a.put(5, 10)

        test_problem.clock = 15
        test_problem.add_event([a], [], lambda _: [], name="ta")
        bindings = test_problem.bindings()

        # because of the priority, the binding must be for the token with value 10
        self.assertEqual(len(bindings), 1, "there must be one binding")
        self.assertEqual(bindings[0][0][0][1].value, 10, "the first binding must be for the token with value 10")
        # the enabling time of the binding must be equal to the current clock time
        self.assertEqual(bindings[0][1], test_problem.clock, "the enabling time of a binding must be equal to the current clock time")
        # and the clock must be shifted to 20, because the token with value 10 is only available at time 20
        self.assertEqual(test_problem.clock, 20, "the clock time is now 20")

    def test_priority_driven_prio_between_simvars_before_current_time(self):
        test_problem = SimProblem()

        a = test_problem.add_var("a", priority=lambda token: -token.value)
        a.put(9, 15); a.put(10, 20); a.put(1, 5); a.put(5, 10)
        b = test_problem.add_var("b", priority=lambda token: token.value)
        b.put(8, 15); b.put(3, 20); b.put(4, 5); b.put(6, 10)

        test_problem.clock = 15
        test_problem.add_event([a, b], [], lambda x, y: [], name="tab")
        bindings = test_problem.bindings()
        self.assertEqual(len(bindings), 1, "there must be one binding")
        # according to priority the binding must be for the token with value 10 and 3
        self.assertEqual(bindings[0][0][0][1].value, 10, "the first binding must be for the token with value 10")
        self.assertEqual(bindings[0][0][1][1].value, 3, "the first binding must be for the token with value 3")
        # the enabling time of the binding must be equal to the current clock time
        self.assertEqual(bindings[0][1], test_problem.clock, "the enabling time of a binding must be equal to the current clock time")
        # and the clock must be shifted to 20, because the token with value 10 is only available at time 20
        self.assertEqual(test_problem.clock, 20, "the clock time is now 20")

    def test_priority_driven_prio_after_current_time(self):
        test_problem = SimProblem()

        a = test_problem.add_var("a", priority=lambda token: -token.value)
        a.put(9, 25); a.put(10, 20); a.put(1, 35); a.put(5, 30)

        test_problem.clock = 15
        test_problem.add_event([a], [], lambda _: [], name="ta")
        bindings = test_problem.bindings()

        # according to priority and the current time, only the token with value 10 is available
        self.assertEqual(len(bindings), 1, "there must be one binding")
        self.assertEqual(bindings[0][0][0][1].value, 10, "the first binding must be for the token with value 10")

    def test_time_driven_prio_with_two_simevents_before_current_time(self):
        test_problem = SimProblem()

        a = test_problem.add_var("a")
        a.put(9, 15); a.put(10, 20); a.put(1, 5); a.put(5, 10)
        b = test_problem.add_var("b")
        b.put(8, 15); b.put(3, 20); b.put(4, 5); b.put(6, 10)

        test_problem.clock = 15
        test_problem.add_event([a], [], lambda x: [], name="ta")
        test_problem.add_event([b], [], lambda x: [], name="tb")
        bindings = test_problem.bindings()
        self.assertEqual(len(bindings), 2, "there must be two bindings")
        # according to priority the binding must be for the token with value 1 and 8
        self.assertEqual(bindings[0][0][0][1].value, 1, "the first binding must be for the token with value 1")
        self.assertEqual(bindings[1][0][0][1].value, 4, "the second binding must be for the token with value 8")
        # the enabling time of the bindings must be equal to the current clock time
        self.assertEqual(bindings[0][1], test_problem.clock, "the enabling time of a binding must be equal to the current clock time")
        self.assertEqual(bindings[1][1], test_problem.clock, "the enabling time of a binding must be equal to the current clock time")

    def test_time_driven_prio_with_two_simevents_one_after_current_time(self):
        test_problem = SimProblem()

        a = test_problem.add_var("a")
        a.put(9, 25); a.put(10, 20); a.put(1, 30); a.put(5, 35)
        b = test_problem.add_var("b")
        b.put(8, 25); b.put(3, 20); b.put(4, 5); b.put(6, 10)

        test_problem.clock = 15
        test_problem.add_event([a], [], lambda x: [], name="ta")
        test_problem.add_event([b], [], lambda x: [], name="tb")
        bindings = test_problem.bindings()
        self.assertEqual(len(bindings), 1, "there must be one binding")
        # according to priority the binding must be for the token with value 4
        self.assertEqual(bindings[0][0][0][1].value, 4, "the first binding must be for the token with value 4")
        # the enabling time of the bindings must be equal to the current clock time
        self.assertEqual(bindings[0][1], test_problem.clock, "the enabling time of a binding must be equal to the current clock time")

    def test_time_driven_prio_with_two_simevents_after_current_time(self):
        test_problem = SimProblem()

        a = test_problem.add_var("a")
        a.put(9, 25); a.put(10, 20); a.put(1, 30); a.put(5, 35)
        b = test_problem.add_var("b")
        b.put(8, 25); b.put(3, 20); b.put(4, 30); b.put(6, 35)

        test_problem.clock = 15
        test_problem.add_event([a], [], lambda x: [], name="ta")
        test_problem.add_event([b], [], lambda x: [], name="tb")
        bindings = test_problem.bindings()
        self.assertEqual(len(bindings), 2, "there must be two bindings")
        # according to priority the binding must be for the token with value 10 and 3
        # there is no order between these bindings, so either the first is 10 and the second 3, or vice versa
        self.assertIn(bindings[0][0][0][1].value, [10, 3], "the first binding must be for the token with value 10 or 3")
        self.assertIn(bindings[1][0][0][1].value, [10, 3], "the second binding must be for the token with value 10 or 3")
        # the enabling time of the bindings must be equal to the time of the tokens
        self.assertEqual(bindings[0][1], 20, "the enabling time of a binding must be equal to the time of the token")
        self.assertEqual(bindings[1][1], 20, "the enabling time of a binding must be equal to the time of the token")

    def test_bpmn_priority_driven_prio(self):
        test_problem = SimProblem()

        def priority(token):
            return token.value[1]
        task1_queue = test_problem.add_var("task1_queue", priority=priority)
        task2_queue = test_problem.add_var("task2_queue", priority=priority)
        done = test_problem.add_var("done")

        resource = test_problem.add_var("resource")
        resource.put("r1")
        resource.put("r2")
        resource.put("r3")

        prototype.BPMNStartEvent(
            test_problem, [], [task1_queue], "", 1, 
            behavior=lambda id: SimToken((id, randint(1, 2)))
        )

        prototype.BPMNTask(test_problem, [task2_queue, resource], [done, resource], "task2", lambda c, r: [SimToken((c, r), delay=2)])

        prototype.BPMNTask(test_problem, [task1_queue, resource], [task2_queue, resource], "task1", lambda c, r: [SimToken((c, r), delay=2)])

        start1_count = 0
        start2_count = 0
        while test_problem.clock <= 50:
            bindings = test_problem.bindings()
            (binding, time, event) = test_problem.binding_priority(bindings)
            test_problem.fire((binding, time, event))

            # tokens with higher priority must always start first
            if event._id == "task1<task:start>":
                start1_count += 1
                prio = binding[0][1].value[1]
                for token in task1_queue.marking:
                    self.assertGreaterEqual(token.value[1], prio, "tokens with higher priority must always start first")

            if event._id == "task2<task:start>":
                start2_count += 2
                prio = binding[0][1].value[1]
                for token in task2_queue.marking:
                    self.assertGreaterEqual(token.value[1], prio, "tokens with higher priority must always start first")

        self.assertGreater(start1_count, 10, "there are at least 10 starts of task 1")
        self.assertGreater(start2_count, 10, "there are at least 10 starts of task 2")


class TestReporters(unittest.TestCase):
    
    def test_reporter_callback(self):

        class TestReporter(Reporter):
            def __init__(self):
                self.reported = []
            def callback(self, timed_binding):
                self.reported.append(timed_binding)

        test_problem = SimProblem()
        a = test_problem.add_var("a")
        b = test_problem.add_var("b")
        a.put("a1", 1)
        test_problem.add_event([a], [b], lambda x: [SimToken("b1", delay=1)], name="a_to_b")
        reporter = TestReporter()
        test_problem.simulate(10, reporter=reporter)

        # the reporter should have been called once with the binding for the event a_to_b, at time 1
        self.assertEqual(len(reporter.reported), 1, "the reporter should have been called once")
        (binding, time, event) = reporter.reported[0]
        self.assertEqual(binding[0][1].value, "a1", "the binding should be for the token with value a1")
        self.assertEqual(time, 1, "the time should be 1")
        self.assertEqual(event._id, "a_to_b", "the event should be a_to_b")

    def test_outputreporter_callback(self):

        class TestReporter(OutputReporter):
            def __init__(self):
                self.reported = []
            def callback(self, input_binding, time, event, output_binding):
                self.reported.append((input_binding, time, event, output_binding))

        test_problem = SimProblem()
        a = test_problem.add_var("a")
        b = test_problem.add_var("b")
        a.put("a1", 1)
        test_problem.add_event([a], [b], lambda x: [SimToken("b1", delay=1)], name="a_to_b")
        output_reporter = TestReporter()
        test_problem.simulate(10, reporter=output_reporter)

        # the output reporter should have printed the binding for the event a_to_b, at time 1
        self.assertEqual(len(output_reporter.reported), 1, "the output reporter should have been called once")
        (input_binding, time, event, output_binding) = output_reporter.reported[0]
        self.assertEqual(input_binding[0][1].value, "a1", "the input binding should be for the token with value a1")
        self.assertEqual(time, 1, "the time should be 1")
        self.assertEqual(event._id, "a_to_b", "the event should be a_to_b")
        self.assertEqual(output_binding[0][1].value, "b1", "the output binding should be for the token with value b1")

    def test_list_of_reporters(self):
        class TestReporter(Reporter):
            def __init__(self):
                self.reported = []
            def callback(self, timed_binding):
                self.reported.append(timed_binding)

        class TestOutputReporter(OutputReporter):
            def __init__(self):
                self.reported = []
            def callback(self, input_binding, time, event, output_binding):
                self.reported.append((input_binding, time, event, output_binding))

        test_problem = SimProblem()
        a = test_problem.add_var("a")
        b = test_problem.add_var("b")
        a.put("a1", 1)
        test_problem.add_event([a], [b], lambda x: [SimToken("b1", delay=1)], name="a_to_b")
        reporter = TestReporter()
        output_reporter = TestOutputReporter()
        test_problem.simulate(10, reporter=[reporter, output_reporter])

        # both reporters should have been called once with the binding for the event a_to_b, at time 1
        self.assertEqual(len(reporter.reported), 1, "the reporter should have been called once")
        self.assertEqual(len(output_reporter.reported), 1, "the output reporter should have been called once")


class TestSimulationHorizon(unittest.TestCase):

    def test_simulate_defers_future_events_and_resumes(self):
        for problem_type in (SimProblem, DecProblem):
            with self.subTest(problem_type=problem_type.__name__):
                problem = problem_type()
                waiting = problem.add_var("waiting")
                for time in (0, 5, 20):
                    waiting.put(time, time)
                fired = []

                def consume(value):
                    fired.append((value, problem.clock))
                    return []

                problem.add_event([waiting], [], consume)
                problem.simulate(10)
                self.assertEqual(fired, [(0, 0), (5, 5)])
                self.assertEqual(problem.clock, 5)
                self.assertEqual([token.value for token in waiting.marking], [20])

                waiting.put(7, 7)
                problem.simulate(10)
                self.assertEqual(fired, [(0, 0), (5, 5), (7, 7)])
                self.assertEqual(problem.clock, 7)
                problem.simulate(20)
                self.assertEqual(fired, [(0, 0), (5, 5), (7, 7), (20, 20)])
                self.assertEqual(problem.clock, 20)

    def test_simulate_reports_only_events_within_horizon(self):
        for problem_type in (SimProblem, DecProblem):
            with self.subTest(problem_type=problem_type.__name__):
                problem = problem_type()
                waiting = problem.add_var("waiting")
                waiting.put("future", 20)
                problem.add_event([waiting], [], lambda _: [], name="consume")
                reporter = Reporter()
                output_reporter = OutputReporter()
                with patch.object(reporter, "callback") as callback, \
                        patch.object(output_reporter, "callback") as output_callback:
                    problem.simulate(10, reporter=[reporter, output_reporter])
                    callback.assert_not_called()
                    output_callback.assert_not_called()
                    self.assertEqual(problem.clock, 0)
                    problem.simulate(20, reporter=[reporter, output_reporter])
                    callback.assert_called_once()
                    output_callback.assert_called_once()
                    self.assertEqual(callback.call_args.args[0][1], 20)
                    self.assertEqual(output_callback.call_args.args[1], 20)


class TestDecisionProblem(unittest.TestCase):

    def test_add_decision_registers_event(self):
        problem = DecProblem()
        a = problem.add_var("a")
        b = problem.add_var("b")

        decision = problem.add_decision([a], [b], lambda x: [SimToken(x)], name="decide")

        self.assertTrue(problem.is_deciding, "DecProblem starts in deciding state")
        self.assertIn(decision, problem.events, "decision is a regular event in the model")
        self.assertIn(decision, problem.decision_events, "decision is tracked as decision event")

    def test_decision_mode_alternates_with_regular_drain_without_clock_advance(self):
        class TraceReporter(Reporter):
            def __init__(self):
                self.events = []

            def callback(self, timed_binding):
                self.events.append(timed_binding[2]._id)

        problem = DecProblem(binding_priority=SimProblem.PRIORITY_BINDING)
        decision_in = problem.add_var("decision_in")
        regular_in = problem.add_var("regular_in")

        decision_in.put("d1", 0)
        decision_in.put("d2", 0)

        problem.add_decision([decision_in], [regular_in], lambda d: [SimToken("r_" + d)], name="decide")
        problem.add_event([regular_in], [], lambda _: [], name="regular")

        reporter = TraceReporter()
        problem.simulate(duration=0, reporter=reporter)

        self.assertEqual(
            reporter.events,
            ["decide", "regular", "decide", "regular"],
            "decision events are alternated with draining regular events at same clock",
        )
        self.assertEqual(problem.clock, 0, "clock does not advance during decision-mode processing")
        self.assertFalse(problem.is_deciding, "problem exits deciding state when no decision is enabled")

    def test_multiple_regular_events_are_drained_before_next_decision(self):
        class TraceReporter(Reporter):
            def __init__(self):
                self.events = []

            def callback(self, timed_binding):
                self.events.append(timed_binding[2]._id)

        problem = DecProblem(binding_priority=SimProblem.PRIORITY_BINDING)
        decision_in = problem.add_var("decision_in")
        regular1_in = problem.add_var("regular1_in")
        regular2_in = problem.add_var("regular2_in")

        decision_in.put("d1", 0)
        decision_in.put("d2", 0)

        problem.add_decision(
            [decision_in],
            [regular1_in, regular2_in],
            lambda d: [SimToken("r1_" + d), SimToken("r2_" + d)],
            name="decide",
        )
        problem.add_event([regular1_in], [], lambda _: [], name="regular_1")
        problem.add_event([regular2_in], [], lambda _: [], name="regular_2")

        reporter = TraceReporter()
        problem.simulate(duration=0, reporter=reporter)

        self.assertEqual(
            reporter.events,
            ["decide", "regular_1", "regular_2", "decide", "regular_1", "regular_2"],
            "after each decision, all enabled regular events at current clock are drained before next decision",
        )
        self.assertEqual(problem.clock, 0, "clock should not advance while handling decision-time work")

    def test_clock_forward_for_regular_waits_for_all_decisions_up_to_current_clock(self):
        class TraceReporter(Reporter):
            def __init__(self):
                self.events = []

            def callback(self, timed_binding):
                self.events.append((timed_binding[2]._id, timed_binding[1]))

        problem = DecProblem(binding_priority=SimProblem.PRIORITY_BINDING)
        decision_in = problem.add_var("decision_in")
        regular_in = problem.add_var("regular_in")

        decision_in.put("d0", 0)
        decision_in.put("d1", 1)
        regular_in.put("r1", 1)

        problem.add_decision([decision_in], [], lambda _: [], name="decide")
        problem.add_event([regular_in], [], lambda _: [], name="regular")

        reporter = TraceReporter()
        problem.simulate(duration=1, reporter=reporter)

        self.assertEqual(
            reporter.events,
            [("decide", 0), ("decide", 1), ("regular", 1)],
            "regular work at moved-forward clock should wait until all decisions at or before that clock are done",
        )
        self.assertEqual(problem.clock, 1, "clock should move forward to 1 to execute the regular event")

    def test_clock_forward_for_next_decision_waits_for_all_current_time_decisions(self):
        class TraceReporter(Reporter):
            def __init__(self):
                self.events = []

            def callback(self, timed_binding):
                self.events.append((timed_binding[2]._id, timed_binding[1]))

        problem = DecProblem(binding_priority=SimProblem.PRIORITY_BINDING)
        decision_in = problem.add_var("decision_in")
        regular_in = problem.add_var("regular_in")

        decision_in.put("d0a", 0)
        decision_in.put("d0b", 0)
        decision_in.put("d2", 2)

        problem.add_decision([decision_in], [regular_in], lambda d: [SimToken("r_" + d)], name="decide")
        problem.add_event([regular_in], [], lambda _: [], name="regular")

        reporter = TraceReporter()
        problem.simulate(duration=2, reporter=reporter)

        self.assertEqual(
            reporter.events,
            [
                ("decide", 0),
                ("regular", 0),
                ("decide", 0),
                ("regular", 0),
                ("decide", 2),
                ("regular", 2),
            ],
            "next decision at a future clock should happen only after all decisions at current clock are completed",
        )
        self.assertEqual(problem.clock, 2, "clock should move forward to execute the next decision")


if __name__ == '__main__':
    unittest.main()

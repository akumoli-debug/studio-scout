"""Common route preparation is local to a single eligible row."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from studio import cases, channels, checkpoints, offers, pipeline, suppression
if __package__:
    from .test_case_routes import coach
else:
    from test_case_routes import coach


class ChannelReuse(unittest.TestCase):
    def setUp(self):
        root=TemporaryDirectory()
        self.addCleanup(root.cleanup)
        for guard in (patch.object(checkpoints,"ROOT",Path(root.name)/"cases"),
                      patch("socket.socket.connect",side_effect=AssertionError("Offline only")),
                      patch("studio.connectors._http",side_effect=AssertionError("Offline only"))):
            guard.start()
            self.addCleanup(guard.stop)
        rows=cases.candidates(cases.read(Path("licensing/run/study.json")))
        self.queue=pipeline.scout(rows,profile=offers.STUDIO_SCOPE)

    def test_one_analysis_per_eligible_row_produces_all_route_specific_briefs(self):
        original=deepcopy(self.queue)
        context=coach()
        with patch.object(channels.deals,"source",wraps=channels.deals.source) as scores, \
             patch.object(channels.calls,"extract",wraps=channels.calls.extract) as topics, \
             patch.object(channels.targeting,"expanded",wraps=channels.targeting.expanded) as previews, \
             patch.object(channels.signals,"company_fit",wraps=channels.signals.company_fit) as fits:
            plan=channels.plan(self.queue,offers.STUDIO_SCOPE,context)
        self.assertEqual(self.queue,original)
        self.assertEqual((len(plan["rows"]),plan["eligible"],len(plan["channel_names"])),(30,25,15))
        self.assertEqual([x.call_count for x in (scores,topics,previews,fits)],[25]*4)
        for row,entry in zip(self.queue,plan["rows"],strict=True):
            self.assertFalse(entry["approved_for_contact"])
            routes=entry["channels"]
            if entry["hold"]:
                self.assertEqual(routes,{})
                continue
            self.assertEqual(set(routes),set(channels.CHANNELS))
            for key,brief in routes.items():
                self.assertEqual(brief,channels.brief(row,key,context,offers.STUDIO_SCOPE))
                self.assertEqual(brief["approach"]["channel"],key)
                self.assertEqual((brief["targeting"]["role"],brief["approach"]["check"]),channels.PLAYBOOK[key])
                self.assertFalse(brief["sending_enabled"] or brief["automatic_activation"])

    def test_mutations_never_reach_siblings_or_future_runs(self):
        row=next(r for r in self.queue if not r["hold"])
        result=channels.plan([row,row],offers.STUDIO_SCOPE)
        result["channel_names"].clear()
        left,right=(r["channels"] for r in result["rows"])
        left["direct"]["evidence"]["excluded"]["mistake"]=1
        left["direct"]["targeting"]["role"]="changed"
        left["direct"]["approach"].clear()
        left["direct"]["coach"].clear()
        self.assertEqual(len(channels.CHANNELS),15)
        self.assertEqual(left["desk"],right["desk"])
        self.assertEqual(right["direct"],channels.brief(row,"direct"))
        self.assertRaises(ValueError,channels.brief,row,"unknown")

    def test_hold_and_opt_out_always_rerun_before_any_common_analysis(self):
        row=next(r for r in self.queue if not r["hold"])
        self.assertEqual(channels.plan([row],offers.STUDIO_SCOPE)["eligible"],1)
        suppression.register(row)
        with patch.object(channels.deals,"source",side_effect=AssertionError("Scored a hold")):
            held=channels.plan([row],offers.STUDIO_SCOPE)["rows"][0]
            self.assertEqual((held["channels"],held["hold"]),({},"suppressed"))
            self.assertRaises(ValueError,channels.plan,[dict(row,synthetic=True)],offers.STUDIO_SCOPE)

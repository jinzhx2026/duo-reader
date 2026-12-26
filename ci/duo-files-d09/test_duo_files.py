import unittest
import duo_files as d


class DuoIdentity(unittest.TestCase):
    def test_selection_exact_model_and_runtime(self):
        inventory=[dict(identifier=d.KIND,name="iPhone Duo")]
        good=[dict(identifier=d.RUNTIME,version="27.3",isAvailable=True,supportedDeviceTypes=[dict(identifier=d.KIND)])]
        self.assertEqual(d.select(inventory,good),d.KIND)
        for changed in [dict(good[0],version="27.2"),dict(good[0],isAvailable=False),
                        dict(good[0],supportedDeviceTypes=[])]:
            with self.assertRaises(RuntimeError): d.select(inventory,[changed])
        with self.assertRaises(RuntimeError): d.select([dict(identifier="other",name="iPhone Duo")],good)

    def test_boot_identity(self):
        row=dict(udid="u",state="Booted",isAvailable=True,deviceTypeIdentifier=d.KIND)
        self.assertEqual(d.confirm({d.RUNTIME:[row]},"u",d.KIND,d.MODEL,"27.3"),row)
        for model,version in (("iPhone18,3","27.3"),(d.MODEL,"27.2")):
            with self.assertRaises(RuntimeError): d.confirm({d.RUNTIME:[row]},"u",d.KIND,model,version)
        with self.assertRaises(RuntimeError):
            d.confirm({d.RUNTIME:[dict(row,state="Shutdown")]},"u",d.KIND,d.MODEL,"27.3")

    def test_distinct_outer_mapping(self):
        outer="(1) LCD:\n Screen ID: 1\n Pixel Size: {1398, 2034}\n"
        inner="(3) LCD-1:\n Screen ID: 3\n Pixel Size: {2007, 2853}\n"
        self.assertEqual(d.panel(outer),("1",[1398,2034]))
        self.assertEqual(d.panel(outer+inner),("1",[1398,2034]))
        for bad in (inner,outer+outer,outer.replace("1398","1206"),outer+inner.replace("3)","1)").replace("ID: 3","ID: 1")):
            with self.assertRaises(RuntimeError): d.panel(bad)

import unittest

from service_dispatch import classify, has_loader


class Dispatch(unittest.TestCase):
    def setUp(self):
        self.hidl = "R_ARM_JUMP_SLOT vendor::samsung::hardware::tlc::ucm::V2_0::ISehUcm::getService()"
        self.aidl = "R_AARCH64_JUMP_SLOT aidl::vendor::samsung::hardware::tlc::ucm::ISehUcm::fromBinder()"
        self.lookup = "R_AARCH64_JUMP_SLOT AServiceManager_checkService@LIBBINDER_NDK"

    def test_transport(self):
        self.assertEqual(classify(self.hidl, "ucm"), ("hidl", ["getService"]))
        self.assertEqual(classify(self.aidl+"\n"+self.lookup, "ucm"), ("aidl", ["checkService"]))

    def test_unresolved_transport(self):
        for text in (self.aidl, self.lookup, self.hidl.replace("ucm", "iccc"),
                     self.hidl.replace("JUMP_SLOT", "RELATIVE"), self.hidl+"\n"+self.aidl):
            with self.assertRaises(ValueError):
                classify(text, "ucm")

    def test_loader(self):
        self.assertTrue(has_loader({"dlopen@LIBC", "dlsym@LIBC"}))
        self.assertFalse(has_loader({"dlopen@LIBC"}))

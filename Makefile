MODULE_TOPDIR = ../..

PGM = v.in.gsriver

include $(MODULE_TOPDIR)/include/Make/Script.make
include $(MODULE_TOPDIR)/include/Make/Html.make

default: script html

"""
Woman_1 (id=6713)
├── parents: Adam_1 (id=0)
└── parents: Man_1 (id=6714)
    └── spouse: Eve_1 (id=1)
        └── spouse: Man_1 (ciclo)
"""
from model import *
from besser.BUML.metamodel.object import ObjectModel
import datetime

################
# OBJECT MODEL #
################
adam_1_obj = Adam("Adam_1").attributes(id=0).build()
eve_1_obj = Eve("Eve_1").attributes(id=1).build()
man_1_obj = Man("Man_1").attributes(id=6714).build()
woman_1_obj = Woman("Woman_1").attributes(id=6713).build()

adam_1_obj.children = woman_1_obj
eve_1_obj.spouse_of = man_1_obj
man_1_obj.children = woman_1_obj
man_1_obj.spouse_of = eve_1_obj

# Object Model instance
object_model: ObjectModel = ObjectModel(
    name="instance_847_Person",
    objects={adam_1_obj, eve_1_obj, man_1_obj, woman_1_obj}
)

# ROOT Woman_1

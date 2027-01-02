"""
Adam_1 (id=0)
├── parents: Adam_2 (id=0)
└── spouse: Eve_1 (id=1)
    ├── parents: Man_1 (id=23065)
    └── spouse: Adam_1 (ciclo)
"""
from model import *
from besser.BUML.metamodel.object import ObjectModel
import datetime

################
# OBJECT MODEL #
################
adam_1_obj = Adam("Adam_1").attributes(id=0).build()
adam_2_obj = Adam("Adam_2").attributes(id=0).build()
eve_1_obj = Eve("Eve_1").attributes(id=1).build()
man_1_obj = Man("Man_1").attributes(id=23065).build()

adam_1_obj.spouse_of = eve_1_obj
adam_2_obj.children = adam_1_obj
eve_1_obj.spouse_of = adam_1_obj
man_1_obj.children = eve_1_obj

# Object Model instance
object_model: ObjectModel = ObjectModel(
    name="instance_357_Adam",
    objects={adam_1_obj, adam_2_obj, eve_1_obj, man_1_obj}
)

# ROOT Adam_1

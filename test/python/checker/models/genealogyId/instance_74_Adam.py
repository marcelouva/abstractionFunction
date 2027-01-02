"""
Adam_1 (id=0)
├── parents: Adam_2 (id=0)
│   └── parents: Woman_1 (id=1254)
└── spouse: Man_1 (id=1253)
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
man_1_obj = Man("Man_1").attributes(id=1253).build()
woman_1_obj = Woman("Woman_1").attributes(id=1254).build()

adam_1_obj.spouse_of = man_1_obj
adam_2_obj.children = adam_1_obj
man_1_obj.spouse_of = adam_1_obj
woman_1_obj.children = adam_2_obj

# Object Model instance
object_model: ObjectModel = ObjectModel(
    name="instance_74_Adam",
    objects={adam_1_obj, adam_2_obj, man_1_obj, woman_1_obj}
)

# ROOT Adam_1

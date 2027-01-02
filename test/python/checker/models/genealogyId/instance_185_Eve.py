"""
Eve_1 (id=1)
├── parents: Eve_2 (id=1)
│   └── parents: Man_1 (id=5498)
└── spouse: Woman_1 (id=5497)
    └── spouse: Eve_1 (ciclo)
"""
from model import *
from besser.BUML.metamodel.object import ObjectModel
import datetime

################
# OBJECT MODEL #
################
eve_1_obj = Eve("Eve_1").attributes(id=1).build()
eve_2_obj = Eve("Eve_2").attributes(id=1).build()
man_1_obj = Man("Man_1").attributes(id=5498).build()
woman_1_obj = Woman("Woman_1").attributes(id=5497).build()

eve_1_obj.spouse_of = woman_1_obj
eve_2_obj.children = eve_1_obj
man_1_obj.children = eve_2_obj
woman_1_obj.spouse_of = eve_1_obj

# Object Model instance
object_model: ObjectModel = ObjectModel(
    name="instance_185_Eve",
    objects={eve_1_obj, eve_2_obj, man_1_obj, woman_1_obj}
)

# ROOT Eve_1

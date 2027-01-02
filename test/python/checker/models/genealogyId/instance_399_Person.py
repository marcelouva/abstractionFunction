"""
Woman_1 (id=2105)
├── parents: Eve_1 (id=1)
└── parents: Eve_2 (id=1)
    └── spouse: Adam_1 (id=0)
        └── spouse: Eve_2 (ciclo)
"""
from model import *
from besser.BUML.metamodel.object import ObjectModel
import datetime

################
# OBJECT MODEL #
################
adam_1_obj = Adam("Adam_1").attributes(id=0).build()
eve_1_obj = Eve("Eve_1").attributes(id=1).build()
eve_2_obj = Eve("Eve_2").attributes(id=1).build()
woman_1_obj = Woman("Woman_1").attributes(id=2105).build()

adam_1_obj.spouse_of = eve_2_obj
eve_1_obj.children = woman_1_obj
eve_2_obj.children = woman_1_obj
eve_2_obj.spouse_of = adam_1_obj

# Object Model instance
object_model: ObjectModel = ObjectModel(
    name="instance_399_Person",
    objects={adam_1_obj, eve_1_obj, eve_2_obj, woman_1_obj}
)

# ROOT Woman_1

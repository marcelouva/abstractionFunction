"""
Library_1 (address="San Martin 100", name="Central", telephone="358-4600000", web_page="www.central.org")
└── books: !error(no existe el getter Library.getMissing())
"""
from model import *
from besser.BUML.metamodel.object import ObjectModel
import datetime

################
# OBJECT MODEL #
################
library_1_obj = Library("Library_1").attributes(address="San Martin 100", name="Central", telephone="358-4600000", web_page="www.central.org").build()

# Object Model instance
object_model: ObjectModel = ObjectModel(
    name="instance_1_Library_test",
    objects={library_1_obj}
)

# ROOT Library_1
# OMITTED Library_1.books: getter failed: no existe el getter Library.getMissing()

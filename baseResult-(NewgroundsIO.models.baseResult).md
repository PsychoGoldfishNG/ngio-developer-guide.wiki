# baseResult

Every component will have a corresponding result model.  This class can manage any methods and properties used by all result models.

## Abstract Properties

 * **success** (boolean) - If true, the associated component executed successfully. If false, an error value should be provided...
 * **error** (NewgroundsIO.models.objects.error) - If a component failed, this object should be present with additional information.
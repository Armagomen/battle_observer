import types

from armagomen._logger import IALogger
from helpers import dependency

logger = dependency.instance(IALogger)

base_before_override = {}


def find_similar_attr_name(obj, target_name):
    attrs = dir(obj)
    if target_name in attrs:
        return target_name
    for name in attrs:
        if target_name in name:
            logger.logDebug('{} {}', target_name, name)
            return name
    logger.logError("overrideError: method >> {} << do not find in >> {} <<", target_name, str(obj))
    return None


def _get_full_module_path(obj):
    if hasattr(obj, '__module__'):
        module_path = obj.__module__
    elif hasattr(obj, '__package__'):
        module_path = obj.__package__
    else:
        module_path = ''

    if hasattr(obj, '__name__'):
        object_name = obj.__name__
    elif hasattr(obj, '__class__') and hasattr(obj.__class__, '__name__'):
        object_name = obj.__class__.__name__
    else:
        object_name = str(obj)

    return "{0}.{1}".format(module_path, object_name)


def overrideMethod(wg_obj, _method_name='__init__'):
    """
    Decorator for safely monkey-patching methods, functions,
    or static methods of BigWorld game engine objects.

    Stores the original target in the base_before_override dictionary
    to allow future rollbacks via cancelOverride.

    :param wg_obj: Target object, class, or module to be patched.
    :param _method_name: Name or partial name of the method to replace (defaults to '__init__').
    :return: The wrapper function to be used as a decorator.
    """
    method_name = find_similar_attr_name(wg_obj, _method_name)

    def outer(new_method):
        if method_name is None:
            return new_method
        obj_path = _get_full_module_path(wg_obj)
        full_name_with_class = "{0}.{1}*{2}".format(obj_path, method_name, new_method.__name__)
        if full_name_with_class in base_before_override:
            logger.logDebug('overrideMethod: {} already added to storage', full_name_with_class)
            return new_method
        old_method = getattr(wg_obj, method_name, None)
        if callable(old_method):
            base_before_override[full_name_with_class] = old_method
            wrapped = lambda *a, **kw: new_method(old_method, *a, **kw)

            if not isinstance(wg_obj, types.ModuleType):
                cls = wg_obj if hasattr(wg_obj, '__bases__') else getattr(wg_obj, '__class__', None)
                raw_attr = cls.__dict__.get(method_name) if cls and hasattr(cls, '__dict__') else None

                if isinstance(raw_attr, classmethod):
                    unwrapped_func = old_method.im_func
                    wrapped = classmethod(lambda *a, **kw: new_method(unwrapped_func, *a, **kw))
                elif isinstance(old_method, types.FunctionType):
                    wrapped = staticmethod(wrapped)

            setattr(wg_obj, method_name, wrapped)
            logger.logDebug('overrideMethod: Set override to {}.{} >> {func}', obj_path, method_name, func=new_method)
        else:
            logger.logError('overrideMethod: {}.{} is not callable', obj_path, method_name)

        return new_method

    return outer


def cancelOverride(wg_obj, _method_name, replaced_name):
    method_name = find_similar_attr_name(wg_obj, _method_name)
    if method_name is not None:
        obj_path = _get_full_module_path(wg_obj)
        full_name_with_class = '{0}.{1}*{2}'.format(obj_path, method_name, replaced_name)

        if full_name_with_class in base_before_override:
            setattr(wg_obj, method_name, base_before_override.pop(full_name_with_class))
            logger.logDebug('cancelOverride: override {} removed', full_name_with_class)


def toggleOverride(obj, method_name, func, enable):
    if enable:
        overrideMethod(obj, method_name)(func)
    else:
        cancelOverride(obj, method_name, func.__name__)

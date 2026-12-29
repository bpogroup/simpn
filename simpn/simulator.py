import inspect
import traceback
from sortedcontainers import SortedKeyList
try:
    import simpn.visualisation as vis
except ImportError:
    pass

from random import choice
from typing import List, Dict 
from enum import Enum, auto
from copy import deepcopy


class Describable:
    """
    A class that can provide a description of itself for visualisation purposes.
    """
    class Style(Enum):
        HEADING = auto()
        NORMAL = auto()
        BOLD = auto()
        BOXED = auto()

    def get_description(self):
        """
        Returns a description of the object. This is can be used for visualisation purposes.
        The description is a list of tuples, where each tuple has the form ('text', styles) a text element with the specified styles, where styles is a list of elements of Describable.Style.
        :return: a list of tuples.
        """
        return []


class Marking(SortedKeyList):
    """
    A Marking is a SortedKeyList of tokens.
    It does everything a SortedKeyList does, but ensures that all elements are SimToken.
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for token in self:
            if not isinstance(token, SimToken):
                raise TypeError("Marking must be a list of tokens. Element " + str(token) + " does not appear to be a token.")
    
    def add(self, value):
        """Add an element to the sorted list, ensuring it's a SimToken."""
        if not isinstance(value, SimToken):
            raise TypeError("Marking must contain only SimToken elements. Element " + str(value) + " does not appear to be a token.")
        super().add(value)
    
    def update(self, iterable):
        """Update the sorted list with elements from an iterable, ensuring all are SimToken."""
        for value in iterable:
            if not isinstance(value, SimToken):
                raise TypeError("Marking must contain only SimToken elements. Element " + str(value) + " does not appear to be a token.")
        super().update(iterable)
    
    def __setitem__(self, index, value):
        """Set an element at the given index, ensuring it's a SimToken."""
        if not isinstance(value, SimToken):
            raise TypeError("Marking must contain only SimToken elements. Element " + str(value) + " does not appear to be a token.")
        super().__setitem__(index, value)
    


class SimVar(Describable):
    """
    A simulation variable SimVar has an identifier and a marking.
    A simulation variable can have multiple values. These values are available at particular times.
    For example, a variable van have the value 1 at time 0 (denoted as 1@0) and also 2@0.
    These values are also called tokens. Multiple tokens are called a marking of the variable.
    The marking is represented as a sorted list, which keeps tokens in the order of their priority, by default this is their timestamp.
    The functions put and remove, put and remove tokens in such a way that the order is maintained.

    :param _id: the identifier of the SimVar.
    :param priority: a function that takes a token as input and returns a value that is used to sort the tokens in the order in which they will be processed (lower values first). The default is processing in the order of the time of the token.
    """

    def __init__(self, _id, priority=None):
        self._id = _id
        if priority == None:
            priority = lambda token: token.time
            self._sorted_by_time = True
        else:
            self._sorted_by_time = False
        self.marking = Marking(key=priority)
        self.checkpoints = dict()
        self.queue = SimVarQueue(self)
        self.visualize = True
        self.visualize_edges = True

    def put(self, value, time=0):
        """
        Put a token value in the SimVar at a particular time.

        :param value: the value to put in the SimVar.
        :param time: the time to make this value available at.
        """
        token = SimToken(value, time)
        self.add_token(token)

    def add_token(self, token, count=1):
        """
        Adds a token value in the SimVar.

        :param token: the token value to put in the SimVar.
        :param count: the number of times to put the token value in the SimVar (defaults to 1 time).
        """
        self.marking.add(token)

    def remove_token(self, token):
        """
        Removes a token value (once) from the SimVar.

        :param token: the token value to remove from the SimVar.
        """
        if token in self.marking:
            self.marking.remove(token)
        else:
            raise LookupError("No token '" + token + "' at place '" + str(self) + "'.")          
    
    def get_id(self):
        return self._id
    
    def __str__(self):
        return self._id

    def __repr__(self):
        return self.__str__()

    def store_checkpoint(self, name):
        """
        Stores a checkpoint of the SimVar marking with the given name. The checkpoint can be restored later with restore_checkpoint.
        """
        self.checkpoints[name] = [token.copy() for token in self.marking]
    
    def restore_checkpoint(self, name):
        """
        Restores the SimVar marking from the checkpoint with the given name.
        """
        if name in self.checkpoints:
            self.marking.clear()
            for token in self.checkpoints[name]:
                self.add_token(token)
        else:
            raise LookupError("No checkpoint '" + name + "' at place '" + str(self) + "'.")

    def get_visualisation(self):
        return vis.PlaceViz(self)

    def set_invisible(self):
        self.visualize = False

    def set_invisible_edges(self):
        self.visualize_edges = False
    
    def get_description(self):
        description = [(self._id + ": SimVar", Describable.Style.HEADING) ]        
        description.append( (" ", Describable.Style.NORMAL) )
        description.append( ("Marking:", Describable.Style.NORMAL) )
        for token in self.marking:
            description.append( (str(token), Describable.Style.BOXED) )
        return description


class SimVarQueue(SimVar):
    """
    A simulation variable that contains the queue of tokens from another SimVar.
    The identifier of this SimVar is <simvar_id>.queue, where simvar_id is the _id of the SimVar of which it contains the queue.
    Regular SimVar have a queue property that refers to their SimVarQueue variable.
    """
    QUEUE_SUFFIX = ".queue"
    
    def __init__(self, simvar):
        self._id = simvar._id + SimVarQueue.QUEUE_SUFFIX
        self.simvar = simvar
        self.visualize = True
        self.visualize_edges = True

    @property
    def marking(self):
        token = SimToken(list(self.simvar.marking), 0)
        return [token]

    def put(self, value, time=0):
        pass

    def add_token(self, token, count=1):
        # adding a queue token means adding an entire queue.
        if count != 1:
            raise TypeError(self._id + ": the queue is placed back multiple times (count != 1). However, there can only be one queue.")
        # we check if the token is a list of tokens (i.e. a queue) and if so, we add all tokens in the queue.
        try:
            for t in token:
                if not isinstance(t, SimToken):
                    raise TypeError(self._id + ": something went wrong placing the queue back with value " + str(token) + ". Element " + str(t) + " does not appear to be a token, but the queue must be a list of tokens. Maybe you just added a value, not a token?")
                self.simvar.add_token(t)
        except:
            raise TypeError(self._id + ": something went wrong placing the queue back with value " + str(token) + ".")

    def remove_token(self, token):
        # removing a queue token means removing the queue.
        # However, the queue object should remain intact, because that is the same object that is passed as a token.
        # Therefore, we set the marking to a new empty list.
        self.simvar.marking = Marking(key=self.simvar.marking.key)

    def __str__(self):
        return self._id

    def __repr__(self):
        return self.__str__()	
    

class SimVarTime(SimVar):
    """
    A simulation variable that contains the simulation time.
    This variable only always has a single token value, which is the simulation time.
    The identifier of this SimVar is 'time', which consequently is a reserved name.
    """
    TIME_ID = "time"
    
    def __init__(self, problem):
        self._id = SimVarTime.TIME_ID
        self.checkpoints = dict()
        self.problem = problem
        self.visualize = True
        self.visualize_edges = True

    @property
    def marking(self):
        token = SimTokenTime(None, problem=self.problem)
        return Marking([token])

    def put(self, value, time=0):
        pass

    def add_token(self, token, count=1):
        pass

    def remove_token(self, token):
        pass

    def __str__(self):
        return self._id

    def __repr__(self):
        return self.__str__()


class SimEvent(Describable):
    """
    A simulation event SimEvent that can happen when tokens are available on all of its
    incoming SimVar and its guard evaluates to True. When it happens, it consumes a token from each
    of its incoming SimVar and produces a token on each of its outgoing places according to `behavior`.
    The behavior takes just the values of the SimVar as input, but produces tokens as output: values with a delay.
    The delay can also be 0, meaning the token is produced with 0 delay.
    For example, consider the event with `incoming` `SimVar` [a, b] that have 2@1 and 2@1.
    The event has `outgoing` `SimVar` [c, d], behavior lambda a, b: [(a + b)@+1, (a - b)@+2].
    This event can happen for a = 2@1 and b = 2@1. Thus, it will happen at time 1, generating
    [3@+1, 1@+2] according to its behavior. Therefore, after the event has happened, c and d
    will have the tokens 3@2 and 1@3.

    If the state_accessor is set, the guard and behavior functions will also have access to the entire state of the simulator via a state parameter.
    This parameter will be passed as the first parameter to the guard and behavior functions, and can be used to access the markings of all SimVar in the simulator via state.simvar_name, where simvar_name is the _id of the SimVar.

    :param _id: the identifier of the event.
    :param incoming: a list of incoming SimVar of the event.
    :param outgoing: a list of outgoing SimVar of the event
    :param guard: a function that takes as many parameters as there are incoming SimVar. The function must evaluate to True or False for all possible values of SimVar. The event can only happen for values for which the guard function evaluates to True.
    :param behavior: a function that takes as many parameters as there are incoming SimVar. The function must return a list with as many elements as there are outgoing SimVar. The elements must be tokens that carry the resulting values and the delay with which these values become available. When the event happens, the function is performed on the incoming SimVar and the result of the function is put on the outgoing SimVar with the corresponding delays.
    :param state_accessor: a function that takes no parameters and returns the state of the simulator.
    """

    def __init__(self, _id, guard=None, behavior=None, incoming=None, outgoing=None, state_accessor=None):
        self._id = _id
        self.guard = guard
        if state_accessor is not None and guard is not None:
            encapsulated_guard = lambda *args, **kwargs: guard(state_accessor, *args, **kwargs)
            self.guard = encapsulated_guard
        if incoming is None:
            self.incoming = []
        else:
            self.incoming = incoming
        if outgoing is None:
            self.outgoing = []
        else:
            self.outgoing = outgoing
        self.behavior = behavior
        if state_accessor is not None:
            encapsulated_behavior = lambda *args, **kwargs: behavior(state_accessor, *args, **kwargs)
            self.behavior = encapsulated_behavior
        self.visualize = True
        self.visualize_edges = True
        self.visualization_of_edges = None

    def set_guard(self, func):
        """
        Set the guard function.

        :param func: a function with as many input parameters as there are incoming SimVar, which generates a list with as many elements as there are outgoing SimVar.
        """
        self.guard = func

    def set_inflow(self, incoming):
        """
        Set the incoming SimVar.

        :param incoming: a list of SimVar.
        """
        self.incoming = incoming

    def set_outflow(self, outgoing):
        """
        Set the outgoing SimVar.

        :param outgoing: a list of SimVar.
        """
        self.outgoing = outgoing

    def set_behavior(self, behavior):
        """
        Set the behavior.

        :param behavior: the behavior to set.
        """
        self.behavior = behavior

    def get_id(self):
        return self._id

    def __str__(self):
        return self._id

    def __repr__(self):
        return self.__str__()

    def get_visualisation(self):
        return vis.TransitionViz(self)

    def set_invisible(self):
        self.visualize = False

    def set_invisible_edges(self):
        self.visualize_edges = False

    def set_visualization_of_edges(self, edges):
        """
        Sets the specific edges to visualize. Only the specified edges will be visualized.
        Edges must be specified as either (a: SimVar, self) or (self, b: SimVar).
        Precondition: for each edge (a, self), a must be in self.incoming; for each edge (self, b), b must be in self.outgoing.

        :param edges: a list of edges to visualize.
        """
        for (a, b) in edges:
            if a == self and b not in self.outgoing:
                raise ValueError("Edge (" + str(a) + ", " + str(b) + ") is not a valid outgoing edge for event " + str(self) + ".")
            if b == self and a not in self.incoming:
                raise ValueError("Edge (" + str(a) + ", " + str(b) + ") is not a valid incoming edge for event " + str(self) + ".")

        self.visualization_of_edges = edges

    def get_description(self):
        description = [(self._id + ": SimEvent", Describable.Style.HEADING)]
        return description


class SimGlobalEvent(SimEvent):
    """
    A global simulation event is a special kind of SimEvent that has access to the entire state of the simulator.
    For that reason, its guard and behavior function have (only) a state parameter.
    Via this state parameter, it can access the markings of all SimVar in the simulator, using state.simvar_name.
    Each marking is an ordered list of SimToken.
    The global event must have a guard function that describes when it is enabled.
    The behavior function must return the empty list, because the event does not have outgoing SimVar. 
    The behavior function should perform its changes to the state via the state variable, and not by returning tokens.
    Note that changing the markings should be done with care, as each marking is supposed to stay a sorted list of tokens.

    :param _id: the identifier of the event.
    :param guard: a function that takes exactly one parameter, the state of the simulator. The function must evaluate to True or False for all possible states of the simulator. The event can only happen for states for which the guard function evaluates to True.
    :param behavior: a function that takes exactly one parameter, the state of the simulator. When the event happens, the function is performed on the state.
    """

    def __init__(self, _id, guard=None, behavior=None, state_accessor=None):
        encapsulated_behavior = lambda: behavior(state=state_accessor)
        encapsulated_guard = lambda: guard(state=state_accessor)
        super().__init__(_id, guard=encapsulated_guard, behavior=encapsulated_behavior)


class SimTokenValue:
    """
    A data structure to enable the handling of values and named attributes
    associated with tokens. By convention, the first possible value held
    by the structure is it's identity or `id`.

    :param id: 
        :type:`object`
        the identity of this token.

    :param ...values:
        :type:`List[object]`
        a list of unnamed attributes, or comma passed values passed to the
        constructor.

    :param ...dict_values:
        :type:`Dict[str,object]`
        a dictionary of named attributes, or named parameters passed to the
        constructor.

    --------
    Examples
    --------

    With this class, values of tokens can be built in a pythonic manner
    without much fuss and avoids using tuples everywhere.

    .. code-block:: 
    
        # create a new value!
        val = SimTokenValue("a1", 1, 'a', mary='alice', joe={ 'value' : 5})
        # you can grab the identity of the token
        id = val.id # or val[0]
        # but you can still pretend to have a tuple
        print(val[1])
        # but for named arguments, you can use the dot notation on the value
        print(val.mary)
        print(val[3]) # same as above
        # to ensure that immutable state is kept you can quickly make an
        # equivalent value reference
        copy_of_val = val.clone()
        # you can quickly update values as well
        val.mary= 'ham'
        val['joe'] = 'spam'
    """

    def __init__(self, id, *values:List[object], **dict_values:Dict[str,object]):
        tmp = [id] + list(values)
        
        self._id = id
        self._named_start = len(values) + 1
        self._names = sorted(list(dict_values.keys()))
        for key in self._names:
            if (hasattr(self, key)):
                raise ValueError(
                    f"SimTokenValue has duplicate keys in parameter list" \
                    + f" :: {key}"
                    )
            setattr(self, key, dict_values[key])
            tmp.append(dict_values[key])

        self._values = tmp

    @property
    def id(self) -> object:
        """
        Returns the identity of the token.
        """
        return self._id

    def clone(self) -> 'SimTokenValue':
        """
        Returns a clone of itself. When working within a behaviour and you
        want to make changes to the state of the token, best practice is to
        do so on a clone.

        :returns SimTokenValue:
        """
        return deepcopy(self)

    def positional_values(self) -> List[object]:
        """
        Returns the positional values of this token value (excluding ``id``).
        """
        return list(self._values[1:self._named_start])

    def named_values(self) -> Dict[str, object]:
        """
        Returns a dictionary with all named values of this token value.
        """
        return dict((name, self[name]) for name in self._names)

    def with_named_updates(self, **dict_values:Dict[str, object]) -> 'SimTokenValue':
        """
        Returns a new token value with updated named values.

        Existing named values are copied and overridden by ``dict_values``.
        Positional values and ``id`` are preserved.
        """
        merged_named_values = self.named_values()
        merged_named_values.update(dict_values)
        return SimTokenValue(self.id, *self.positional_values(), **merged_named_values)
    
    def __hash__(self):
        return self._values.__hash__()

    def __str__(self):
        result = "("
        for val in self._values[:self._named_start]:
            result += f"{val}, "
        for name in self._names:
            result += f"{name}={self[name]}, "
        result = result[:-2] + ")"
        return result

    def __repr__(self):
        ret = f"SimTokenValue({repr(self._values[0])}, "

        for val in self._values[1:self._named_start]:
            ret += f"{repr(val)}, "

        named_values = dict( 
            (key,val) 
            for key,val 
            in zip(self._names, self._values[self._named_start:])
        )
        ret += f"**{repr(named_values)})"

        return ret
    
    def __eq__(self, value):
        if isinstance(value, SimTokenValue):
            return self._values == value._values
        else:
            return tuple(self._values) == value
    
    def __getitem__(self, key, default_val=None):
        if isinstance(key, str):
            if hasattr(self, key):
                return getattr(self, key)
            else:
                return default_val
        elif isinstance(key, int) or isinstance(key, slice):
            return self._values[key]
        else:
            raise TypeError(f"The given key {key} was neither a str nor a int.")
        
    def __setattr__(self, key, value):
        if (hasattr(self, '_names') and hasattr(self, '_values') and hasattr(self, '_named_start')):
            if (key in ["id", "_id"]):
                raise TypeError("You cannot change the identity of a token.")
            
            if hasattr(self, key):
                index = self._named_start + self._names.index(key)
                self._values[index] = value 
            else:
                self._names.append(key)
                self._values.append(value)
        super().__setattr__(key, value)
        
    def __setitem__(self, key, value):
        if key == 0:
            raise TypeError("You cannot change the identity of a token.")

        if isinstance(key, str):
            setattr(self, key, value)
            if hasattr(self, key):
                index = self._named_start + self._names.index(key)
                self._values[index] = value 
            else:
                self._names.append(key)
                self._values.append(value)
        elif isinstance(key, int):
            self._values[key] = value 
            if key >= self._named_start:
                index = key - self._named_start
                key = self._names[index]
                setattr(self, key, value)
        else:
            raise TypeError(f"The given key {key} was neither a str nor a int.")

    def __len__(self):
        return len(self._values)
    
    def __iter__(self):
        return iter(self._values)

class SimToken:
    """
    A token SimToken, which is a possible value of a SimVar. A token has a value and the time at which this value is available in a SimVar.
    When the SimToken is used as the return value of an event behavior, the delay can be used. This represents the delay with which the value will be available.
    The value will then be available at <time of event> + <delay>.

    :param value: the value of the token.
    :param time: the time at which the value is available. 
    :param delay: should only be used when returning the token from an event behavior. The value represents the delay. The token will then be available as <time of event> + <delay>.

    """
    def __init__(self, value, time=0, delay=0):
        self.value = value
        self.time = time
        self.delay = delay

    def __eq__(self, token):
        return self.value == token.value and self.time == token.time

    def __lt__(self, token):
        if isinstance(token.value, dict) and isinstance(self.value, dict):
            return self.time < token.time or (self.time == token.time and list(self.value.values()) < list(token.value.values()))
        elif isinstance(token.value, (str, int, float, complex, bool)) and isinstance(self.value, (str, int, float, complex, bool)):
            return self.time < token.time or (self.time == token.time and self.value < token.value)
        elif isinstance(token.value, (list, tuple)) and isinstance(self.value, (list, tuple)):
            return self.time < token.time or (self.time == token.time and str(self.value) < str(token.value)) #relied on string just to impose a strict ordering
        elif isinstance(self.value, dict) and isinstance(token.value, (str, int, float, complex, bool, list, tuple)):
            return self.time < token.time or (self.time == token.time and list(self.value.values()) < [token.value])
        elif isinstance(self.value, (str, int, float, complex, bool, list, tuple)) and isinstance(token.value, dict):
            return self.time < token.time or (self.time == token.time and [self.value] < list(token.value.values()))
        elif isinstance(self.value, (list, tuple)) and isinstance(token.value, (str, int, float, complex, bool)):
            return self.time < token.time or (self.time == token.time and self.value < [token.value])
        elif isinstance(self.value, (str, int, float, complex, bool)) and isinstance(token.value, (list, tuple)):
            return self.time < token.time or (self.time == token.time and [self.value] < token.value)
        else:
            raise TypeError("Unsupported comparison between '{}' and '{}'".format(type(self.value), type(token.value)))

    def __hash__(self):
        return (self.value, self.time).__hash__()

    def __str__(self):
        result = str(self.value)
        if self.time is not None:
            result += "@" + str(self.time)
        return result

    def __repr__(self):
        return self.__str__()
    
    def copy(self):
        return SimToken(self.value, self.time)
    
    def __getattr__(self, name):
        """
        Enable accessing dictionary keys as attributes when value is a dict,
        or forwarding attribute access to value when it's an object with that attribute.
        Only called when the attribute is not found through normal means.
        """        
        try:
            value = object.__getattribute__(self, 'value')
            # First check if value is a dict and has the key
            if isinstance(value, dict) and name in value:
                return value[name]
            # Otherwise, try to get the attribute from value (for objects like SimTokenValue)
            if hasattr(value, name):
                return getattr(value, name)
        except AttributeError:
            pass
        raise AttributeError(f"'{type(self).__name__}' object has no attribute '{name}'")
    
    def __setattr__(self, name, val):
        """
        Enable setting dictionary keys as attributes when value is a dict,
        or forwarding attribute setting to value when it's an object with that attribute.
        Reserved attributes (value, time, delay) and private attributes are always set normally.
        """
        # Reserved attributes and private attributes should always be set normally
        if name in ('value', 'time', 'delay') or name.startswith('_'):
            object.__setattr__(self, name, val)
        else:
            # Check if value has been set
            try:
                value = object.__getattribute__(self, 'value')
                # If value is a dict, set the key
                if isinstance(value, dict):
                    value[name] = val
                # If value has the attribute, set it on value
                elif hasattr(value, name):
                    setattr(value, name, val)
                else:
                    object.__setattr__(self, name, val)
            except AttributeError:
                # value hasn't been set yet, so set as normal attribute
                object.__setattr__(self, name, val)


class SimTokenTime(SimToken):
    """
    A token that represents the simulation time.
    This token only always has a single value, which is the simulation time.
    The value will be taken from the clock of the simulator through an attribute function,
    so it always has the correct value at the time of firing.
    """
    def __init__(self, value, time=0, delay=0, problem=None):
        self._problem = problem
        
    @property
    def value(self):
        return self._problem.clock
    
    @property
    def time(self):
        return 0
    
    @property
    def delay(self):
        return 0


class StateAccessor:
    """
    A class that provides easy access to the state of the simulator.
    It works, such that the marking of each place can be accessed as an attribute of the StateAccessor with the same name as the place. 
    For example, if there is a place with name "p1", then the marking of this place can be accessed as state_accessor.p1.
    """
    def __init__(self, problem):
        object.__setattr__(self, 'problem', problem)
    
    def __getattr__(self, var_name):
        if var_name not in self.problem.id2node:
            raise AttributeError("No node with name " + var_name + ".")
        node = self.problem.id2node[var_name]
        if isinstance(node, SimVar):
            return node.marking
        else:
            raise AttributeError("Node with name " + var_name + " is not a SimVar.")
    
    def __setattr__(self, var_name, marking):
        if var_name == 'problem':
            object.__setattr__(self, var_name, marking)
            return
        if var_name == SimVarTime.TIME_ID:
            raise AttributeError("Cannot set the value of the time variable. The time variable is automatically updated by the simulator.")
        if var_name not in self.problem.id2node:
            raise AttributeError("No node with name " + var_name + ".")
        if not isinstance(marking, Marking):
            raise TypeError("The marking must be a Marking.")
        node = self.problem.id2node[var_name]
        node.marking = marking


class SimProblem:
    """
    A simulation problem SimProblem, which consists of a collection of simulation variables SimVar and a collection of simulation events SimEvent.
    The simulation has a time and a marking of SimVar. A marking is an assignment of values to SimVar variables (also see SimVar).
    The difference between a normal Python variable and a SimVar is that: (1) a SimVar can have multiple values; and (2) these values have a simulation time
    at which they become available. A SimEvent is a function that takes SimVar values as input and produces SimVar values (also see SimEvent). The difference with normal
    Python functions is that events can happen whenever its incoming SimVar parameters have a value. If a SimVar parameter has multiple values,
    it can happen on any of these values.

    :param debugging: if set to True, produces more information for debugging purposes (defaults to True).
    :param binding_priority: a function that takes a list of binding as input and returns the binding that will be selected in case there are multiple possible bindings to fire (defaults to random selection).
    """
    @staticmethod
    def RANDOM_BINDING(bindings):
        """ Random selection between all bindings. Deprecated: since we now have prioritized bindings per event, this function is equivalent to PRIORITY_QUEUE_BINDING. """
        return choice(bindings)
    
    @staticmethod
    def PRIORITY_BINDING(bindings):
        """ Prioritized bindings per event, and prioritized selection between events. """
        return bindings[0]

    @staticmethod
    def PRIORITY_QUEUE_BINDING(bindings):
        """ Prioritized bindings per event, but random selection between events. """
        return choice(bindings)

    def __init__(self, debugging=True, binding_priority=None):
        self.places = []     
        self.events = []
        self.prototypes = []
        self.id2node = dict()
        self.clock = 0
        self._debugging = debugging
        self.clock_checkpoints = dict()
        if binding_priority is None:
            self.binding_priority = self.PRIORITY_QUEUE_BINDING
        else:
            self.binding_priority = binding_priority
        self.state_accessor = StateAccessor(self)

    def __str__(self):
        result = ""
        result += "P={"
        for i in range(len(self.places)):
            result += str(self.places[i])
            if i < len(self.places) - 1:
                result += ","
        result += "}\n"
        result += "T={"
        for i in range(len(self.events)):
            result += str(self.events[i])
            if self.events[i].guard is not None:
                result += "[" + self.events[i].guard.__name__ + "]"
            result += ":" + self.events[i].behavior.__name__
            if i < len(self.events) - 1:
                result += ","
        result += "}\n"
        arcs = []
        for t in self.events:
            for p in t.incoming:
                arcs.append("(" + str(p) + "," + str(t) + ")")
            for p in t.incoming:
                arcs.append("(" + str(t) + "," + str(p) + ")")
        result += "A={"
        for i in range(len(arcs)):
            result += arcs[i]
            if i < len(arcs) - 1:
                result += ","
        result += "}\n"
        markings = []
        for p in self.places:
            if len(p.marking) > 0:
                mstr = str(p) + ":["
                ti = 0
                for token in p.marking:
                    mstr += str(token)
                    if ti < len(p.marking) - 1:
                        mstr += ", "
                    ti += 1
                markings.append(mstr + "]")
        result += "M={"
        for i in range(len(markings)):
            result += markings[i]
            if i < len(markings) - 1:
                result += ","
        result += "}"                
        return result

    def add_var(self, name, priority=None):
        """
        Creates a new SimVar with the specified name as identifier. Adds the SimVar to the problem and returns it.

        :param name: a name for the SimVar.
        :param priority: a function that takes a token as input and returns a value that is used to sort the tokens in the order in which they will be processed (lower values first). The default is processing in the order of the time of the token.
        :return: a SimVar with the specified name as identifier.
        """
        # Generate and add SimVar
        result = SimVar(name, priority=priority)
        self.add_prototype_var(result)
        return result
    def add_place(*args, **kwargs):
        """
        Adds a SimVar to the problem. This function is a wrapper around add_var for people with a Petri-net background.
        """
        self = args[0]
        return self.add_var(*(args[1:]), **kwargs)

    def add_prototype_var(self, var):
        """
        Adds the SimVar to the problem. This function should only be used for prototypes.
        """
        # Check name
        name = var.get_id()
        if name in self.id2node:
            raise TypeError("Node with name " + name + " already exists. Names must be unique.")
        if name.endswith(SimVarQueue.QUEUE_SUFFIX):
            raise TypeError("Cannot create SimVar with name " + name + ". Names ending with " + SimVarQueue.QUEUE_SUFFIX + " are reserved for SimVar queues. They are automatically generated.")
        if name == SimVarTime.TIME_ID:
            raise TypeError("Cannot create SimVar with name " + name + ". " + SimVarTime.TIME_ID + " is reserved for the time variable. If you just want to get the time variable, use the .var() method instead.")

        # Add SimVar
        self.places.append(var)
        self.id2node[name] = var

    def add_prototype_event(self, event):
        """
        Adds the SimEvent to the problem. This function should only be used for prototypes.        
        """
        # Check name
        name = event.get_id()
        if name in self.id2node:
            raise TypeError("Node with name " + name + " already exists. Names must be unique.")

        # Add SimEvent
        self.events.append(event)
        self.id2node[name] = event

    def event(self, name):
        """
        Returns the SimEvent with the given name.
        Raises an exception if no such SimEvent exists.

        :param name: the name of the SimEvent.
        :return: the SimEvent with the given name or an Error.
        """
        if name in self.id2node:
            if isinstance(self.id2node[name], SimEvent):
                return self.id2node[name]
            else:
                raise TypeError(name + " is not a SimEvent.")
        else:
            raise LookupError("SimEvent " + name + ": does not exist.")
    def transition(*args, **kwargs):
        """
        Returns the SimEvent with the given name. This function is a wrapper around event for people with a Petri-net background.
        """
        self = args[0]
        return self.event(*(args[1:]), **kwargs)


    def var(self, name):
        """
        Returns the SimVar with the given name.
        Raises an error if no such SimVar exists.

        :param name: the name of the SimVar.
        :return: the SimVar with the given name or an Error.
        """
        if name in self.id2node:
            if isinstance(self.id2node[name], SimVar):
                return self.id2node[name]
            else:
                raise TypeError(name + " is not a SimVar.")
        elif name == SimVarTime.TIME_ID:
            # Generate and add SimVarTime
            time_var = SimVarTime(self)
            self.places.append(time_var)
            self.id2node[time_var._id] = time_var
            return time_var
        else:
            raise LookupError("SimVar " + name + ": does not exist.")
    def place(*args, **kwargs):
        """
        Returns the SimVar with the given name. This function is a wrapper around var for people with a Petri-net background.
        """
        self = args[0]
        return self.var(*(args[1:]), **kwargs)

    def store_checkpoint(self, name):
        """
        Stores the state of the simulator as a checkpoint with the given name. The checkpoint can be restored later with restore_checkpoint.
        """
        for p in self.places:
            p.store_checkpoint(name)
        self.clock_checkpoints[name] = self.clock

    def restore_checkpoint(self, name):
        """
        Restores the state of the simulator to the checkpoint with the given name.
        """
        if name not in self.clock_checkpoints:
            raise LookupError("No checkpoint '" + name + "'.")
        for p in self.places:
            p.restore_checkpoint(name)
        self.clock = self.clock_checkpoints[name]

    def add_event(self, inflow, outflow, behavior, name=None, guard=None, state_access=False):
        """
        Creates a new SimEvent with the specified parameters (also see SimEvent). Adds the SimEvent to the problem and returns it.

        :param inflow: a list of incoming SimVar of the event.
        :param outflow: a list of outgoing SimVar of the event/
        :param behavior: a function that takes as many parameters as there are incoming SimVar. The function must return a list with as many elements as there are outgoing SimVar. When the event happens, the function is performed on the incoming SimVar and the result of the function is put on the outgoing SimVar.
        :param name: the identifier of the event.
        :param guard: a function that takes as many parameters as there are incoming SimVar. The function must evaluate to True or False for all possible values of SimVar. The event can only happen for values for which the guard function evaluates to True.
        :param state_access: if True, the behavior and guard functions will be passed a state parameter that contains the entire state of the simulator. This allows the behavior and guard functions to have access to the markings of all SimVar in the simulator, via state.simvar_name, where simvar_name is the _id of the SimVar.
        :return: a SimEvent with the specified parameters.
        """

        # Check name
        t_name = name
        if t_name is None:
            if behavior.__name__ == "<lambda>":
                raise TypeError("Event name must be set or procedure behavior function must be named.")
            else:
                t_name = behavior.__name__
        if t_name in self.id2node:
            raise TypeError("Event " + t_name + ": node with the same name already exists. Names must be unique.")

        # Check inflow
        c = 0
        for i in inflow:
            if not isinstance(i, SimVar):
                raise TypeError("Event " + t_name + ": inflow with index " + str(c) + " is not a SimVar.")
            c += 1

        # Check outflow
        c = 0
        for o in outflow:
            if not isinstance(o, SimVar):
                raise TypeError("Event " + t_name + ": outflow with index " + str(o) + " is not a SimVar.")
            c += 1

        # Check behavior function
        if not callable(behavior):
            raise TypeError("Event " + t_name + ": the behavior must be a function. (Maybe you made it a function call, exclude the brackets.)")
        parameters = inspect.signature(behavior).parameters
        num_mandatory_params = sum(
            1 for p in parameters.values()
            if p.kind not in [inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD] # count all parameters which are not "*args" or "**kwargs"
        )
        expected_num_params = len(inflow) + (1 if state_access else 0)
        if state_access and num_mandatory_params != expected_num_params:
            raise TypeError("Event " + t_name + ": the behavior function must have exactly " + str(expected_num_params) + " parameters (state + " + str(len(inflow)) + " inflow variables), but has " + str(num_mandatory_params) + ".")
        elif not state_access and num_mandatory_params > expected_num_params:
            raise TypeError("Event " + t_name + ": the behavior function must take as many parameters as there are input variables.")

        # Check constraint
        if guard is not None:
            if not callable(guard):
                raise TypeError("Event " + t_name + ": the constraint must be a function. (Maybe you made it a function call, exclude the brackets.)")
            parameters = inspect.signature(guard).parameters
            num_mandatory_params = sum(
                1 for p in parameters.values()
                if p.kind not in [inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD] # count all parameters which are not "*args" or "**kwargs"
            )
            if state_access and num_mandatory_params != expected_num_params:
                raise TypeError("Event " + t_name + ": the guard function must have exactly " + str(expected_num_params) + " parameters (state + " + str(len(inflow)) + " inflow variables), but has " + str(num_mandatory_params) + ".")
            elif not state_access and num_mandatory_params > expected_num_params:
                raise TypeError("Event " + t_name + ": the constraint function must take as many parameters as there are input variables.")

        # Check queue operations: if the inflow is only queue vars, but the outflow is not, we post a warning.
        inflow_queues = all([isinstance(i, SimVarQueue) for i in inflow])
        outflow_queues = all([isinstance(o, SimVarQueue) for o in outflow])
        if inflow_queues and not outflow_queues:
            print("WARNING: Event " + t_name + ": has only queue variables in the inflow, but not in the outflow. This may lead to unexpected behavior, because queues do not have time, so the outflow tokens are produced at time=0.")

        # Generate and add SimEvent
        result = SimEvent(t_name, guard=guard, behavior=behavior, incoming=inflow, outgoing=outflow, state_accessor=self.state_accessor if state_access else None)
        self.events.append(result)
        self.id2node[t_name] = result

        return result
    def add_transition(*args, **kwargs):
        """
        Creates a new SimEvent with the specified parameters. This function is a wrapper around add_event for people with a Petri-net background.
        """
        self = args[0]
        return self.add_event(*(args[1:]), **kwargs)

    def add_global_event(self, behavior, guard, name=None):
        """
        Creates a new SimGlobalEvent with the specified parameters (also see SimGlobalEvent). 
        Adds the SimGlobalEvent to the problem and returns it.

        :param behavior: a function describing the behavior of the global event on the state of the system. The function must return an empty list, because it has 0 outflow variables.
        :param guard: a function describing in which state of the system the event can happen. The function must evaluate to True or False for all possible values of SimVar. The event can only happen for values for which the guard function evaluates to True.
        :param name: the identifier of the event.
        :return: a SimGlobalEvent with the specified parameters.
        """

        # Check name
        t_name = name
        if t_name is None:
            if behavior.__name__ == "<lambda>":
                raise TypeError("Event name must be set or procedure behavior function must be named.")
            else:
                t_name = behavior.__name__
        if t_name in self.id2node:
            raise TypeError("Event " + t_name + ": node with the same name already exists. Names must be unique.")

        # Check behavior function
        if not callable(behavior):
            raise TypeError("Event " + t_name + ": the behavior must be a function. (Maybe you made it a function call, exclude the brackets.)")
        parameters = inspect.signature(behavior).parameters
        num_mandatory_params = sum(
            1 for p in parameters.values()
            if p.kind not in [inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD] # count all parameters which are not "*args" or "**kwargs"
        )
        if num_mandatory_params != 1:
            raise TypeError("Event " + t_name + ": the behavior function must have exactly one parameter; the state parameter.")

        # Check constraint
        if not callable(guard):
            raise TypeError("Event " + t_name + ": the constraint must be a function. (Maybe you made it a function call, exclude the brackets.)")
        parameters = inspect.signature(guard).parameters
        num_mandatory_params = sum(
            1 for p in parameters.values()
            if p.kind not in [inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD] # count all parameters which are not "*args" or "**kwargs"
        )
        if num_mandatory_params != 1:
            raise TypeError("Event " + t_name + ": the constraint function must have exactly one parameter; the state parameter.")

        # Generate and add SimGlobalEvent
        result = SimGlobalEvent(t_name, guard=guard, behavior=behavior, state_accessor=self.state_accessor)
        self.events.append(result)
        self.id2node[t_name] = result

        return result
    
    def add_prototype(self, prototype):
        if len(prototype.places) == 0 and len(prototype.events) == 0:
            raise TypeError("Prototype " + prototype.name + ": does not have any variables or events. That should not be possible, please notify the developer.")
        for place in prototype.places:
            if place not in self.places:
                raise TypeError("Prototype " + prototype.name + ": did not add all its places to the model. That should not be possible, please notify the developer.")
        for event in prototype.events:
            if event not in self.events:
                raise TypeError("Prototype " + prototype.name + ": did not add all its events to the model. That should not be possible, please notify the developer.")
        if prototype.get_id() in self.id2node:
            raise TypeError("Prototype " + prototype.name + ": node with the same name already exists. Names must be unique.")
        self.prototypes.append(prototype)

    def set_binding_priority(self, func):
        """
        Sets the binding priority function.

        :param func: a function that takes a list of binding as input and returns the binding that will be selected in case there are multiple possible bindings to fire.
        """
        self.binding_priority = func

    @staticmethod
    def evaluate_guard(variable_values, event):
        """
        Evaluates the guard condition for the given event on the given variable values.
        
        :param variable_values: the list of values for the parameters of the guard.
        :param event: the event for which to evaluate the guard.
        :return: True if the guard evaluates to True for the given binding, False otherwise.
        """
        enabled = True
        try:
            enabled = event.guard(*variable_values)
        except Exception as e:
            tb = traceback.format_exc()
            raise TypeError("Event " + event + ": guard generates exception for values " + str(variable_values) + ".\n\nOriginal exception:\n" + tb)
        if not isinstance(enabled, bool):
            raise TypeError("Event " + event + ": guard does evaluate to a Boolean for values " + str(variable_values) + ".")
        return enabled
                        
    @staticmethod
    def bfs(incoming_places, combinations, max_time, event, look_beyond=False):
        """        
        Breadth-first search to find a combination of tokens that satisfy the guard.
        If there is no guard, the first combination is returned.
        Initially, look_beyond is False, meaning we only consider combinations, where each token <= max_time.
        If no such combination is found, we set look_beyond to True and continue searching without the max_time constraint.
        Tokens are identified by a combination of indices into the lists of tokens in the incoming places
        (a combination is a tuple (i_1, i_2, ..., i_n) where i_j is the index of the token to be identified in the j-th incoming place).

        :param incoming_places: A list of incoming places to the event.
        :param combinations: A list of tuples, each representing a combination of indices, which identify the tokens to consider as a possible binding.
        :param event: The event for which to find a valid binding.
        :param max_time: The maximum index value to consider when look_beyond is False.
        :param look_beyond: A boolean indicating whether to ignore the max_time constraint.
        :return: The first combination of indices that satisfies the guard, or None if no such combination exists.
        """
        next_combinations = []
        seen = set()

        for t in combinations:
            # if there is no guard, or the guard is satisfied
            # THEN we found a valid combination
            if (event.guard is None or SimProblem.evaluate_guard([event.incoming[i].marking[t[i]].value for i in range(len(t))], event)):
                return t
            for j in range(len(t)):
                if t[j] + 1 >= len(incoming_places[j].marking):
                    continue
                # if the incoming place is sorted by time, and the next token does not satisfy the time constraint, we can skip it
                if event.incoming[j]._sorted_by_time and not look_beyond and event.incoming[j].marking[t[j] + 1].time > max_time:
                    continue
                u = (*t[:j], t[j] + 1, *t[j+1:])
                if u not in seen:
                    next_combinations.append(u)
                    seen.add(u)
        if len(next_combinations) == 0:
            if look_beyond:
                return None
            else:
                return SimProblem.bfs(incoming_places, combinations, max_time, event, True)
        return SimProblem.bfs(incoming_places, next_combinations, max_time, event, look_beyond)

    def event_bindings(self, event):
        """
        Calculates the first binding that enables the given event.
        A binding is a tuple ([(place, token), (place, token), ...], time)
        for which the event's guard function evaluates to True. 
        In case there is no guard function, any combination is also a binding.
        The time of the binding is the time at which the latest token is available.
        Which tokens are considered first is determined by the priority functions of the SimVars.
        The max_time is the current clock time of the simulation.        

        :param event: the event for which to calculate the enabling binding.
        :return: a tuple ([(place, token), (place, token), ...], time)
        """
        incoming = event.incoming
        if len(incoming) == 0 and not isinstance(event, SimGlobalEvent):
            raise Exception("Though it is strictly speaking possible, we do not allow events like '" + str(self) + "' without incoming arcs.")        
        for place in incoming: # if any of the incoming places is empty, there is no binding
            if len(place.marking) == 0:
                return None

        # we perform a breadth-first search over the combinations of tokens, starting with the first token of each incoming place, the first one found that satisfies the guard is returned
        # if no combination is found, we return None
        combinations = [tuple(0 for _ in range(len(incoming)))] # start with the first combination, which is the first token of each incoming place
        max_time = self.clock # initially, we only consider tokens that are available at or before the current clock time
        indices = SimProblem.bfs(incoming, combinations, max_time, event)
        if indices is None: # we did not find a binding
            return None
        else: # we found a binding, the corresponding tokens are at the indices, the time is the max of the times of these tokens
            binding = []
            max_token_time = 0
            for i in range(len(incoming)):
                place = incoming[i]
                token = place.marking[indices[i]]
                binding.append((place, token))
                if token.time > max_token_time:
                    max_token_time = token.time
            return (binding, max_token_time)

    def bindings(self):
        """
        Calculates the set of timed bindings that is enabled over all events in the problem.
        Each binding is a tuple ([(place, token), (place, token), ...], time, event) that represents a single enabling binding.
        If no timed binding is enabled at the current clock time, updates the current clock time to the earliest time at which there is.
        :return: list of tuples ([(place, token), (place, token), ...], time, event)
        """
        timed_bindings = []
        min_enabling_time = None
        for t in self.events:
            timed_binding = self.event_bindings(t)
            if timed_binding is not None:
                (binding, time) = timed_binding
                timed_bindings.append((binding, time, t))
                if min_enabling_time is None or time < min_enabling_time:
                    min_enabling_time = time
        # timed bindings are only enabled if they have time <= clock
        # if there are no such bindings, set the clock to the earliest time at which there are
        if min_enabling_time is not None and min_enabling_time > self.clock:
            self.clock = min_enabling_time

        # now return the untimed bindings + the timed bindings that have time <= clock
        return [(binding, self.clock, t) for (binding, time, t) in timed_bindings if time <= self.clock]
    
    def fire(self, timed_binding):
        """
        Fires the specified timed binding.
        Binding is a tuple ([(place, token), (place, token), ...], time, event)
        """
        (binding, time, event) = timed_binding

        # process incoming places:
        variable_assignment = []
        for (place, token) in binding:
            # remove tokens from incoming places
            place.remove_token(token)
            # assign values to the variables on the arcs
            variable_assignment.append(token.value)

        # calculate the result of the behavior of the event
        try:
            result = event.behavior(*variable_assignment)
        except Exception as e:
            tb = traceback.format_exc()
            raise TypeError("Event " + str(event) + ": behavior function generates exception for values " + str(variable_assignment) + ".\n\nOriginal exception:\n" + tb)
        if self._debugging:
            if type(result) != list:
                raise TypeError("Event " + str(event) + ": behavior function does not generate a list for values " + str(variable_assignment) + ".")
            if len(result) != len(event.outgoing):
                raise TypeError("Event " + str(event) + ": behavior function does not generate as many values as there are output variables for values " + str(variable_assignment) + ".")
            i = 0
            for r in result:
                if r is not None:
                    if isinstance(event.outgoing[i], SimVarQueue):
                        if not isinstance(r, list):
                            raise TypeError("Event " + str(event) + ": does not generate a queue for variable " + str(event.outgoing[i]) + " for values " + str(variable_assignment) + ".")
                    else:
                        if not isinstance(r, SimToken):
                            raise TypeError("Event " + str(event) + ": does not generate a token for variable " + str(event.outgoing[i]) + " for values " + str(variable_assignment) + ".")
                        if not (type(r.delay) is int or type(r.delay) is float):
                            raise TypeError("Event " + str(event) + ": does not generate a numeric value for the delay of variable " + str(event.outgoing[i]) + " for values " + str(variable_assignment) + ".")
                        if not (type(r.time) is int or type(r.time) is float):
                            raise TypeError("Event " + str(event) + ": does not generate a numeric value for the time of variable " + str(event.outgoing[i]) + " for values " + str(variable_assignment) + ".")
                i += 1

        output_binding = []
        for i in range(len(result)):
            if result[i] is not None:
                if isinstance(event.outgoing[i], SimVarQueue):
                    event.outgoing[i].add_token(result[i])
                    output_binding.append((event.outgoing[i], result[i]))
                else:
                    if result[i].time > 0 and result[i].delay == 0:
                        raise TypeError("Deprecated functionality: Event " + str(event) + ": generates a token with a delay of 0, but a time > 0, for variable " + str(event.outgoing[i]) + " for values " + str(variable_assignment) + ". It seems you are using the time of the token to represent the delay.")
                    token = SimToken(result[i].value, time=self.clock + result[i].delay)
                    event.outgoing[i].add_token(token)
                    output_binding.append((event.outgoing[i], token))
    
        return output_binding
    
    def step(self):
        """
        Executes a single step of the simulation.
        If multiple events can happen, one is selected at random.
        Returns the binding that happened, or None if no event could happen.
        """
        bindings = self.bindings()
        if len(bindings) > 0:
            timed_binding = self.binding_priority(bindings)
            self.fire(timed_binding)
            return timed_binding
        return None

    def simulate(self, duration, reporter=None):
        """
        Executes a simulation run for the problem for the specified duration.
        A simulation run executes events until this is no longer possible, or until the specified duration.
        If at any moment multiple events can happen, one is selected at random.
        At the end of the simulation run, the problem is in the state that is the result of the run.
        Events at the specified time are included. If the next event is later, the clock
        remains at its previous value so that the simulation can be resumed.
        If the reporter is set, its callback function is called with parameters (binding, time, event)
        each time a event happens (for a binding at a moment in simulation time).

        :param duration: the absolute time up to which the simulation runs (inclusive).
        :param reporter: a class that implements a callback function, which is called each time a event happens. reporter can also be a list of reporters, in which case the callback function of each reporter is called.
        """
        active_model = True
        while self.clock <= duration and active_model:
            previous_clock = self.clock
            bindings = self.bindings()
            if self.clock > duration:
                self.clock = previous_clock
                break
            if len(bindings) > 0:
                timed_binding = self.binding_priority(bindings)
                output_binding = self.fire(timed_binding)                
                if reporter is not None:
                    if not type(reporter) == list:
                        reporter = [reporter]
                    for r in reporter:
                        # if r inherits from OutputReporter, we call the callback with parameters (input_binding, time, event, output_binding)
                        from simpn.reporters import OutputReporter
                        if isinstance(r, OutputReporter):
                            r.callback(timed_binding[0], timed_binding[1], timed_binding[2], output_binding)
                        else:
                            r.callback(timed_binding)
            else:
                active_model = False


class DecProblem(SimProblem):
    """
    A simulation problem with explicit decision events.

    Decision events are executed in decision mode: while there are enabled decision
    events at the current clock time, one decision event is fired and then regular
    events are drained at the current clock before the next decision is considered.
    During decision mode, the clock does not advance.
    """

    def __init__(self, debugging=True, binding_priority=None):
        super().__init__(debugging=debugging, binding_priority=binding_priority)
        self.is_deciding = True
        self.decision_events = []
        self._decision_needs_regular_drain = False

    def add_decision(self, inflow, outflow, behavior, name=None, guard=None, state_access=False):
        """
        Creates a new decision event with the same signature as add_event,
        adds it to the model, and marks it as a decision event.
        """
        event = self.add_event(inflow, outflow, behavior, name=name, guard=guard, state_access=state_access)
        self.decision_events.append(event)
        return event

    def add_global_decision(self, behavior, guard, name=None):
        """
        Creates a new decision event with the same signature as add_global_event,
        adds it to the model, and marks it as a decision event.
        """
        event = self.add_global_event(behavior, guard, name)
        self.decision_events.append(event)
        return event

    def _is_decision_event(self, event):
        return event in self.decision_events

    def _regular_events(self):
        return [event for event in self.events if event not in self.decision_events]

    def _bindings_at_current_clock(self, events):
        """
        Returns bindings for the provided events that are enabled at or before
        the current clock, without advancing time.
        """
        bindings = []
        for event in events:
            timed_binding = self.event_bindings(event)
            if timed_binding is None:
                continue
            (binding, time) = timed_binding
            if time <= self.clock:
                bindings.append((binding, self.clock, event))
        return bindings

    def _step_with_output(self, max_time=None):
        # Decision mode: clock must not move forward.
        if self.is_deciding:
            # After every decision, drain regular events at the current clock.
            if self._decision_needs_regular_drain:
                regular_bindings = self._bindings_at_current_clock(self._regular_events())
                if len(regular_bindings) > 0:
                    timed_binding = self.binding_priority(regular_bindings)
                    output_binding = self.fire(timed_binding)
                    return timed_binding, output_binding
                self._decision_needs_regular_drain = False

            decision_bindings = self._bindings_at_current_clock(self.decision_events)
            if len(decision_bindings) > 0:
                timed_binding = self.binding_priority(decision_bindings)
                output_binding = self.fire(timed_binding)
                self._decision_needs_regular_drain = True
                return timed_binding, output_binding

            # No enabled decisions left at current time: leave decision mode.
            self.is_deciding = False

        # Normal mode: use regular SimProblem timing semantics.
        previous_clock = self.clock
        bindings = super().bindings()
        if max_time is not None and self.clock > max_time:
            self.clock = previous_clock
            return None, None
        if len(bindings) == 0:
            return None, None

        timed_binding = self.binding_priority(bindings)
        output_binding = self.fire(timed_binding)

        if self._is_decision_event(timed_binding[2]):
            self.is_deciding = True
            self._decision_needs_regular_drain = True

        return timed_binding, output_binding

    def step(self):
        """
        Executes a single step of the simulation.
        Returns the binding that happened, or None if no event could happen.
        """
        timed_binding, _ = self._step_with_output()
        return timed_binding

    def simulate(self, duration, reporter=None):
        """
        Executes a simulation run up to the absolute, inclusive time specified by duration.
        A later event is deferred without advancing the clock, as in SimProblem.simulate.
        """
        active_model = True
        while self.clock <= duration and active_model:
            timed_binding, output_binding = self._step_with_output(max_time=duration)
            if timed_binding is not None:
                if reporter is not None:
                    if not type(reporter) == list:
                        reporter = [reporter]
                    for r in reporter:
                        from simpn.reporters import OutputReporter
                        if isinstance(r, OutputReporter):
                            r.callback(timed_binding[0], timed_binding[1], timed_binding[2], output_binding)
                        else:
                            r.callback(timed_binding)
            else:
                active_model = False
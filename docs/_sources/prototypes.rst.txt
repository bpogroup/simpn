Prototypes
==========

``BPMNEventBasedGateway`` uses the same behavior function and exclusive
choice semantics as ``BPMNExclusiveSplitGateway``, with an event-based
gateway marker. It does not simulate a race between subsequent events, and
the BPMN parser does not currently transform event-based gateways.

.. automodule:: simpn.prototypes
   :members:

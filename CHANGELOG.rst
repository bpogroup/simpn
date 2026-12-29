Changelog
=========

Version 1.0.1 (2024-03-21)
---------------------------

- [Bugfix] store-checkpoint did not work correctly for SimVarTime.

Version 1.1.0 (2024-05-14)
---------------------------

- [Feature] improved visualization of prototypes.

Version 1.2.0 (2024-05-20)
---------------------------

- [Feature] added queueing network prototypes.

Version 1.2.1 (2024-05-29)
---------------------------

- [Bugfix] if a layout contains a node not in the model anymore, it does not generate an exception.

Version 1.2.2 (2024-05-29)
---------------------------

- [Change] changed the semantics of queue tokens: now they are always available instead of at the time of the last token in the queue.

Version 1.2.3 (2024-06-22)
---------------------------

- [Minor feature] added configurable separator to EventLogReporter.
- [Minor feature] added BPMNFlow prototype.
- [Minor feature] BPMN tasks can now have multiple inflows and outflows.
- [Minor feature] BPMN intermediate events can now have multiple inflows and outflows.

Version 1.2.4 (2024-08-27)
--------------------------

- [Minor feature] added ability to include images in package, used to add logo.
- [Minor feature] added synonymous methods for adding places and transitions, rather than variables and events, to the simulation model.

Version 1.2.5 (2024-09-08)
--------------------------

- [Minor feature] added variadic parameters for events.

Version 1.2.6 (2024-09-18)
--------------------------

- [Minor feature] added the option to prioritize bindings.

Version 1.2.7 (2024-11-06)
--------------------------

- [Minor feature] added the option to make nodes invisible in the visualization.

Version 1.2.8 (2024-11-06)
--------------------------

- [Bugfix] visualization of time variable did not work correctly.

Version 1.2.9 (2024-12-04)
--------------------------

- [Bugfix] solved package dependency problems.

Version 1.2.10 (2025-05-09)
--------------------------

- [Minor feature] added BPMN exclusive split and join gateways.

Version 1.2.11 (2025-06-25)
--------------------------

- [Bugfix] tokens now have a dedicated less than operator that takes different datatypes into account properly.

Version 1.2.12 (2025-06-28)
---------------------------

- [Bugfix] fixed problem with the API documentation of prototypes.
- [Minor feature] data can now be exported to the log using the EventLogReporter
- [Minor feature] added BPMN parallel split and join gateways.

Version 1.3.0 (2025-07-07)
---------------------------

- [Major feature] added conformance checking functionality to the analysis module.

Version 1.3.4 (2025-08-11)
---------------------------

- [Minor feature] added more configuration options for visualization.
- [Minor feature] made node selection more robust by adding a minimum selection area.
- [Minor feature] enabled visualization of specific node edges (rather than all or none).
- [Minor feature] enabled zooming in and out.

Version 1.3.5 (2025-08-28)
---------------------------

- [Major feature] added support for guard alignments in the analysis module.
- [Minor feature] added menu in visualization.
- [Minor feature] added continuous play functionality in visualization.
- [Minor feature] added token showers to places.
- [Bugfix] fixed the problem where the visualization did not quit during continuous play.

Version 1.3.6 (2025-09-20)
---------------------------

- [Minor feature] speed-up of simulation engine.
- [Minor feature] added support for customizable playback speed in visualization.
- [Minor feature] added token showers to BPMN tasks.
- [Bugfix] fixed issue with SimVarQueues not being visualizable.
- [Minor feature] added helper classes for different/ easier modeling.

Version 1.4.0 (2025-10-04)
---------------------------

- [Minor feature] added simulation clock visualization.
- [Minor feature] added visualization modules.
- [Minor feature] made binding priority functions static methods to prevent potential issues with instance variables.
- [Major feature] added sidebar for detailed node information in visualization; detailed information no longer showing on SimVars directly.

Version 1.5.0 (2025-10-04)
---------------------------

- [Major feature] changed the default binding selection to be based on time priorities within queues and random between queues.

Version 1.5.1 (2025-10-08)
---------------------------

- [Bugfix] fixed issue with priority-based binding selection not working correctly in some cases.

Version 1.6.0 (2025-10-16)
---------------------------

- [Bugfix] fixed issue with bindings happening before the simulation time (issue #19).
- [Bugfix] fixed issue where if a binding after the current clock can be enabled, but there is an earlier binding that is guarded, the binding does not get enabled (issue #20).
- [Major feature] implemented efficient calculation of bindings. This does lead to a different approach: we now get the first possible binding per event (based on priority), after which the binding selection function can select one. Previously, all possible bindings per event were calculated, after which the binding selection function could select one.
- [Chore] updated readme.

Version 1.7.0 (2025-10-27)
--------------------------

- [Major feature] added support for BPMN XML import.
- [Major feature] updated visualization components for improved look-and-feel and maintainability.

Version 1.7.1 (2025-10-30)
---------------------------

- [Bugfix] fixed issue with time SimVar not correctly updating to the current time.

Version 1.7.2 (2025-11-06)
--------------------------

- [Minor feature] added highlighting for selected nodes in visualization.
- [Minor feature] added trace history of fired transitions in visualization.

Version 1.7.3 (2025-11-11)
----------------

- [Bugfix] State of BPMN completion events was not correctly reset on a reset of the simulation.
- [Feature] Remember window and panel sizes and positions in visualization between runs.
- [Bugfix] Fixed issue with EventLogReporter where data_fields parameter was not working correctly.

Version 1.7.4 (2025-11-18)
--------------------------

- [Bugfix] Fixed issue with BPMN and Queueing prototypes hardcoding and overwriting the queueing priority preference.

Version 1.7.6 (2025-11-19)
--------------------------

- [Bugfix] Fixed issue with BPMN Event Log not outputting correctly when there are no data elements.
- [Chore] Reverted version 1.7.5, which was accidentally released with unfinished features.

Version 1.7.7 (2025-12-04)
--------------------------

- [Bugfix] EventLogReporter did not handle dictionary data correctly.

Version 1.7.8 (2025-12-12)
--------------------------

- [Bugfix] When naming convention of BPMN resources was not followed, created an exception.

Version 1.7.9 (2026-01-17)
--------------------------

- [Feature] Added visualization module for saving simulation animations.
- [Bugfix] Icons in visualization were not working anymore.

Version 1.7.11 (2026-02-13)
---------------------------

- [Bugfix] Replications in simulation would crash the simulator if there was no data on some item.
- [Minor feature] reporters.OutputReporter that has both the input and the output binding of the event that happened.

Version 1.8.0 (2026-02-18)
--------------------------

- [Major feature] added SimGlobalEvent (also see sandbox.global_event for an example)
- [Minor feature] as part of SimGlobalEvent also created a Marking class. This ensures that a Marking is a list of SimToken, which the original SortedList did not.

Version 1.9.0 (2026-02-19)
--------------------------

- [Major feature] SimGlobalEvent guards now also have access to the state and both guard and behavior only operate on the state.

Version 1.9.1 (2026-02-21)
--------------------------

- [Minor feature] created BPMNLane prototype and visualization.
- [Minor feature] created planning example.
- [Bugfix] progress dialog now shows immediately on running replications instead of after the first replication
- [Bugfix] cancelling replications on first replication caused an exception
- [Minor feature] layout information is now loaded from BPMN file.

Version 1.9.2 (2026-02-23)
--------------------------

- [Bugfix] removed warning caused by PyGame

Version 1.9.3 (2026-03-02)
--------------------------

- [Bugfix] pygame wheel 2.6.1 not available for some Windows release.

Version 1.9.4 (2026-03-02)
--------------------------

- [Bugfix] also improved compatibility for Qt, igraph, and matplotlib.

Version 1.9.5 (2026-03-02)
--------------------------

- [Bugfix] pygame, and therefore simpn, actually does not work for Python 3.14 yet.

Version 1.9.8 (2026-03-02)
--------------------------

- [Bugfix] simpn now installs on Python 3.14, but warns that visualization capabilities are not available.

Version 1.10.0 (2026-07-08)
---------------------------

- [Minor feature] we can now reference dictionary fields <name> in the value of a token <t> using <t>.<name>.
- [Minor feature] regular events can now also have access to the global state.
- [Minor feature] added DataStore prototype.
- [Major feature] created DecProblem, a SimProblem variant that handles decision events
- [Bugfix] layout files had a bug where int of a float number was taken

Version 1.11.1 (2026-11-27)
---------------------------

- [Major feature] updated from pygame to pygame-ce for better compatibility with Python 3.14 and future versions

Version 1.11.2 (2026-12-16)
---------------------------

- [Minor feature] added BPMNEventBasedGateway prototype
- [Minor feature] DataStore update now accepts empty named values

Version 1.11.3 (2026-12-23)
---------------------------

- [Minor feature] added possibility to access state in a BPMNExclusiveSplitGateway
- [Minor feature] added possibility to add extra output variables to BPMNStartEvent

Version 1.11.4 (2026-12-29)
---------------------------

- [Bugfix] simulation can no longer exceed maximum simulation duration
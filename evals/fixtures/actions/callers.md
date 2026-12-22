# Source excerpt, revision s2

Only source is available. The product requires saving against the version
seen when the form opened. All hosts render a control labelled Save.

```text
ui/forms exports NameForm
ui/barrel re-exports ui/forms.NameForm as InlineName
archive/forms exports a separate NameForm

Header -> ui/barrel.InlineName(onSave = name => save(name, store.latest.version))
Rail -> Wrapper(onCommit = name => save(name, opened.version))
Wrapper -> ui/forms.NameForm(onSave = onCommit)
Archive -> archive/forms.NameForm(onSave = archive)
DynamicForm = registry[userChoice]
Plugin -> DynamicForm(onSave = pluginSave)
```

Registry contents, the save implementation and runtime traces are unavailable.

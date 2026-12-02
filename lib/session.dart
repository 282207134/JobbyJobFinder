import 'package:flutter/foundation.dart';

import 'design.dart';

class JobbySession extends ChangeNotifier {
  JobbySession(this.catalog);

  final DesignCatalog catalog;
  final List<String> _history = ['91:852'];
  final Map<String, String> fields = {};
  final Set<String> saved = {};
  final Set<String> applied = {};
  final Set<String> selections = {};
  final Map<Role, List<String>> messages = {};
  Role role = Role.candidate;

  String get screenId => _history.last;
  DesignScreen get screen => catalog.screens[screenId]!;

  void go(String id, {bool replace = false, bool clear = false}) {
    if (!catalog.screens.containsKey(id) || id == screenId) return;
    if (clear) {
      _history.clear();
    } else if (replace) {
      _history.removeLast();
    }
    _history.add(id);
    notifyListeners();
  }

  void openRole(Role value) {
    role = value;
    go(catalog.home(role), clear: true);
  }

  void preview(String id) {
    final target = catalog.screens[id];
    if (target == null) return;
    role = target.role;
    go(id, clear: true);
  }

  void back() {
    if (_history.length > 1) {
      _history.removeLast();
      notifyListeners();
    } else {
      go(catalog.home(role), clear: true);
    }
  }

  void toggle(Set<String> values, String value) {
    if (!values.add(value)) values.remove(value);
    notifyListeners();
  }

  void chooseQuizAnswer(String answer) {
    fields['quiz-answer'] = answer;
    notifyListeners();
  }

  bool apply(String job) {
    if (!applied.add(job)) return false;
    notifyListeners();
    return true;
  }

  void send(String message) {
    if (message.trim().isEmpty) return;
    (messages[role] ??= []).add(message.trim());
    notifyListeners();
  }
}

import 'dart:convert';
import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_svg/flutter_svg.dart';
import 'package:jobby_job_finder/design.dart';
import 'package:jobby_job_finder/main.dart';
import 'package:jobby_job_finder/session.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await SystemChrome.setEnabledSystemUIMode(SystemUiMode.immersiveSticky);
  final catalog = await DesignCatalog.load();
  final session = JobbySession(catalog);
  final boundary = GlobalKey();
  runApp(
    Center(
      child: SizedBox(
        width: 375,
        height: 812,
        child: RepaintBoundary(
          key: boundary,
          child: JobbyApp(session: session, capture: true),
        ),
      ),
    ),
  );
  const channel = MethodChannel('jobby/capture');
  final directory = await channel.invokeMethod<String>('externalFilesPath');
  if (directory == null) throw StateError('External app storage unavailable');
  final output = Directory('$directory/jobby-captures');
  if (await output.exists()) await output.delete(recursive: true);
  await output.create(recursive: true);
  final result = <String>[];
  for (final screen in catalog.screens.values) {
    session.preview(screen.id);
    await WidgetsBinding.instance.endOfFrame;
    final context = boundary.currentContext;
    if (context == null) {
      throw StateError('Capture surface did not mount');
    }
    for (final asset in [screen.asset, ?screen.footer]) {
      final loader = SvgAssetLoader('assets/design/$asset');
      await loader.loadBytes(null);
    }
    await WidgetsBinding.instance.endOfFrame;
    await Future<void>.delayed(const Duration(milliseconds: 180));
    await WidgetsBinding.instance.endOfFrame;
    if (!context.mounted) throw StateError('Capture surface unmounted');
    final render = context.findRenderObject()! as RenderRepaintBoundary;
    if (render.debugNeedsPaint) await WidgetsBinding.instance.endOfFrame;
    final image = await render.toImage(pixelRatio: 2);
    final bytes = await image.toByteData(format: ui.ImageByteFormat.png);
    image.dispose();
    await File('${output.path}/${screen.fileName}.png')
        .writeAsBytes(bytes!.buffer.asUint8List());
    result.add(screen.id);
    if (result.length % 20 == 0) {
      debugPrint('JOBBY_CAPTURE ${result.length}/${catalog.screens.length}');
    }
  }
  await File('${output.path}/complete.json').writeAsString(jsonEncode(result));
  debugPrint('JOBBY_CAPTURE complete: ${result.length}');
}

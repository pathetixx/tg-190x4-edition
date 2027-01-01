// This is the source code of AyuGram for Desktop.
//
// We do not and cannot prevent the use of our code,
// but be respectful and credit the original author.
//
// Copyright @Radolyn, 2026
#include "ayu/ayu_infra.h"

#include "ayu/data/ayu_database.h"
#include "ayu/features/translator/ayu_translator.h"
#include "ayu/ui/ayu_logo.h"
#include "ayu/utils/rc_manager.h"
#include "ayu/ayu_lang.h"
#include "ayu/ayu_settings.h"
#include "ayu/ayu_ui_settings.h"
#include "ayu/ayu_worker.h"
#include "lang/lang_cloud_manager.h"
#include "lang/lang_instance.h"
#include "settings.h"
#include "ui/chat/chat_style_radius.h"
#include "window/themes/window_theme.h"

#include <QtCore/QDir>
#include <QtCore/QFile>

#ifdef Q_OS_WIN
#include "ayu/utils/windows_utils.h"
#endif // Q_OS_WIN

namespace AyuInfra {
namespace {

bool ApplyingDefaults = false;

[[nodiscard]] QString DefaultsMarkerPath() {
	return cWorkingDir() + u"tdata/ayu/190x4_defaults"_q;
}

void InitUiSettings() {
	const auto &settings = AyuSettings::getInstance();

	AyuUiSettings::setMonoFont(settings.monoFont());
	AyuUiSettings::setWideMultiplier(settings.wideMultiplier());
	AyuUiSettings::setMaterialSwitches(settings.materialSwitches());
	AyuUiSettings::setAvatarCorners(settings.avatarCorners());
	Ui::SetAppliedBubbleRadius(settings.messageBubbleRadius());
}

void InitDatabase() {
	AyuDatabase::initialize();
}

void InitWorker() {
	AyuWorker::initialize();
}

void InitRCManager() {
	RCManager::getInstance().start();
}

void InitTranslator() {
	Ayu::Translator::TranslateManager::init();
}

void InitIcon() {
#ifdef Q_OS_WIN
	AyuAssets::loadAppIco();
	reloadAppIconFromTaskBar();
#endif
}

} // namespace

void init() {
	AyuLanguage::init();
	InitDatabase();
	InitUiSettings();
	InitIcon();
	InitWorker();
	InitRCManager();
	InitTranslator();
	ApplyingDefaults = !QFile::exists(DefaultsMarkerPath());
	if (ApplyingDefaults) {
		Lang::CurrentCloudManager().switchToLanguage(u"190x4"_q);
	}
}

void applyDefaultTheme() {
	if (!ApplyingDefaults) {
		return;
	}
	ApplyingDefaults = false;
	Window::Theme::ApplyDefaultWithPath(u":/gui/190x4.tdesktop-theme"_q);
	QDir().mkpath(cWorkingDir() + u"tdata/ayu"_q);
	auto marker = QFile(DefaultsMarkerPath());
	if (marker.open(QIODevice::WriteOnly)) {
		marker.close();
	}
}

} // namespace AyuInfra

package net.armagomen.battle_observer.battle.components
{
	import flash.events.Event;
	import flash.text.TextFieldAutoSize;
	import net.armagomen.battle_observer.battle.base.ObserverBattleDisplayable;
	import net.armagomen.battle_observer.utils.Constants;
	import net.armagomen.battle_observer.utils.TextExt;
	
	public class ObserverDateTimesUI extends ObserverBattleDisplayable
	{
		private var dateTime:TextExt;
		private var settings:Object;
		
		public function ObserverDateTimesUI()
		{
			super();
		}
		
		override protected function onPopulate():void 
		{
			super.onPopulate();
			if (this.notInitialized())
			{
				this.settings = this.getSettings();
				var x:Number = this.settings.inBattleX < 0 ? App.appWidth + this.settings.inBattleX : this.settings.inBattleX;
				var y:Number = this.settings.inBattleY < 0 ? App.appHeight + this.settings.inBattleY : this.settings.inBattleY;
				this.dateTime = new TextExt(x, y, Constants.largeText, TextFieldAutoSize.LEFT, this);
			}
		}
		
		override protected function onBeforeDispose():void 
		{
			super.onBeforeDispose();
			this.dateTime = null;
			App.utils.data.cleanupDynamicObject(this.settings);
		}
		
		public function as_setDateTime(text:String):void
		{
			if (dateTime)
			{
				this.dateTime.htmlText = text;
			}
		}
		
		override public function onResizeHandle(event:Event):void
		{
			this.dateTime.x = this.settings.inBattleX < 0 ? App.appWidth + this.settings.inBattleX : this.settings.inBattleX;
			this.dateTime.y = this.settings.inBattleY < 0 ? App.appHeight + this.settings.inBattleY : this.settings.inBattleY;
		}
	}

}
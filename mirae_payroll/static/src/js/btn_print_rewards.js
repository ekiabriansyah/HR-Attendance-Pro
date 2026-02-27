/** @odoo-module */
import { ListController } from "@web/views/list/list_controller";
import { registry } from '@web/core/registry';
import { listView } from '@web/views/list/list_view';
export class WzPrintRewardsController extends ListController {
   setup() {
       super.setup();
   }
   OnPrintRewardstListClick() {
      this.actionService.doAction({
         type: 'ir.actions.act_window',
         res_model: 'wz.report.rewards',
         name :'Form Print Batch Rewards',
         view_mode: 'form',
         view_type: 'form',
         views: [[false, 'form']],
         target: 'new',
         res_id: false,
      });
   }
}
registry.category("views").add("button_in_tree_print_rewards", {
   ...listView,
   Controller: WzPrintRewardsController,
   buttonTemplate: "button_print_rewards_list.ListView.Buttons",
});
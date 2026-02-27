/** @odoo-module */
import { ListController } from "@web/views/list/list_controller";
import { registry } from '@web/core/registry';
import { listView } from '@web/views/list/list_view';

// const { Component, useState, onWillStart, onWillUnmount, orm, request} = owl;
// import { useService } from "@web/core/utils/hooks";

export class WzPayrollLisCrafttController extends ListController {
   setup() {
      // this.test = useState ({ value: "" });        
      // this.orm = useService("orm");
      super.setup();
   }
   // _OngetTest() {
   //    console.log("===============================")
   //    // call function python
   //    let data = this.orm.call('mirae.rewards.run', 'test_print', [[], this.test]);
   // }
   OnAPayrolltListRewardClick() {
    this.actionService.doAction({
       type: 'ir.actions.act_window',
       res_model: 'wz.rewards.post',
       name :'Form Create Batch Rewards',
       view_mode: 'form',
       view_type: 'form',
       views: [[false, 'form']],
       target: 'new',
       res_id: false,
   });
   }
   OnGeneratePayrolltListRewardClick() {
      this.actionService.doAction({
      type: 'ir.actions.act_window',
      res_model: 'wz.rewards',
      name :'Check Rewards',
      view_mode: 'form',
      view_type: 'form',
      views: [[false, 'form']],
      target: 'new',
      res_id: false,
      });
   }
}
registry.category("views").add("button_in_tree_posted_craft", {
   ...listView,
   Controller: WzPayrollLisCrafttController,
   buttonTemplate: "button_payroll_craft_list.ListView.Buttons",
});
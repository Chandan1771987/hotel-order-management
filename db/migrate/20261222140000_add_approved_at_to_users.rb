class AddApprovedAtToUsers < ActiveRecord::Migration[6.0]
  def up
    add_column :users, :approved_at, :datetime
    execute 'UPDATE users SET approved_at = created_at'
  end

  def down
    remove_column :users, :approved_at
  end
end
